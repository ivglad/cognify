from __future__ import annotations

import logging
import math
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from rag.core.interfaces import Reranker
from rag.core.types import RetrievalResult

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class _TokenizerBundle:
    """Инкапсулирует токенизатор и его параметры."""

    tokenizer: Tokenizer
    max_length: int


class BGEOnnxReranker(Reranker):
    """Реранкер на основе квантизированной ONNX-модели семейства BGE."""

    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        self._options = dict(options or {})
        self._runtime = str(self._options.get("runtime") or os.environ.get("RAG_RUNTIME", "cpu")).lower()
        self._batch_size = int(self._options.get("batch_size", 32))
        self._candidate_pool = int(self._options.get("candidate_pool", 64))
        self._normalize = bool(self._options.get("normalize", True))
        self._timeout_ms = self._options.get("timeout_ms")
        self._timeout_ms = int(self._timeout_ms) if self._timeout_ms is not None else None
        self._intra_threads = self._options.get("intra_op_threads")
        self._intra_threads = int(self._intra_threads) if self._intra_threads is not None else None
        self._inter_threads = self._options.get("inter_op_threads")
        self._inter_threads = int(self._inter_threads) if self._inter_threads is not None else None
        self._graph_opt_level = self._options.get("graph_optimization", "ORT_ENABLE_ALL")
        self._provider_options = self._options.get("provider_options")
        self._meta_boost_weight = float(self._options.get("metadata_boost_weight", 0.2))
        if self._provider_options is not None and not isinstance(self._provider_options, Mapping):
            raise TypeError("Параметр provider_options должен быть mapping")

        model_path = self._resolve_model_path()
        tokenizer_bundle = self._load_tokenizer()
        session = self._create_session(model_path)

        self._session = session
        self._tokenizer_bundle = tokenizer_bundle
        self._input_names = [item.name for item in self._session.get_inputs()]
        self._output_name = self._options.get("output_name") or self._session.get_outputs()[0].name

        logger.info(
            {
                "event": "reranker_init",
                "backend": "onnx",
                "runtime": self._runtime,
                "providers": self._session.get_providers(),
                "batch_size": self._batch_size,
                "candidate_pool": self._candidate_pool,
                "max_length": self._tokenizer_bundle.max_length,
            }
        )

    def rerank(self, query: str, candidates: Sequence[RetrievalResult], limit: int) -> Sequence[RetrievalResult]:
        """Переупорядочивает результаты, используя оценки модели."""
        if not candidates:
            return []
        limit = max(limit, 0)
        if limit == 0:
            return []

        pool = self._select_candidate_pool(candidates)
        start_ts = time.perf_counter()

        for batch in self._iter_batches(pool):
            if self._timeout_ms is not None and self._elapsed_ms(start_ts) > self._timeout_ms:
                raise TimeoutError("Превышен таймаут реранкера")

            encoded = self._encode(query, batch)
            scores = self._infer(encoded)
            for candidate, score in zip(batch, scores, strict=False):
                candidate.rerank_score = float(score)
                if self._meta_boost_weight > 0.0:
                    meta_boost = self._compute_metadata_boost(query, candidate)
                    if meta_boost > 0.0:
                        candidate.rerank_score += self._meta_boost_weight * meta_boost

        sorted_pool = sorted(
            pool,
            key=lambda item: (
                -math.inf if item.rerank_score is None else item.rerank_score,
                item.score,
            ),
            reverse=True,
        )
        processed_ids = {id(item) for item in pool}
        tail = [item for item in candidates if id(item) not in processed_ids]

        combined = list(sorted_pool)
        combined.extend(tail)

        duration_ms = self._elapsed_ms(start_ts)
        logger.info(
            {
                "event": "rerank_stats",
                "backend": "onnx",
                "runtime": self._runtime,
                "candidates_total": len(candidates),
                "candidates_processed": len(pool),
                "limit": limit,
                "duration_ms": round(duration_ms, 3),
            }
        )
        return combined[:limit]

    def _select_candidate_pool(self, candidates: Sequence[RetrievalResult]) -> list[RetrievalResult]:
        """Отбирает верхние элементы для инференса."""
        if self._candidate_pool <= 0 or self._candidate_pool >= len(candidates):
            return list(candidates)
        return list(sorted(candidates, key=lambda item: item.score, reverse=True)[: self._candidate_pool])

    def _iter_batches(self, items: Sequence[RetrievalResult]) -> Iterable[list[RetrievalResult]]:
        """Разбивает элементы на батчи фиксированного размера."""
        batch_size = max(self._batch_size, 1)
        for idx in range(0, len(items), batch_size):
            yield list(items[idx : idx + batch_size])

    def _encode(self, query: str, batch: Sequence[RetrievalResult]) -> dict[str, np.ndarray]:
        """Подготавливает входные тензоры для ONNX с учётом парных текстов."""
        tokenizer = self._tokenizer_bundle.tokenizer
        max_length = self._tokenizer_bundle.max_length
        # Токенизатор сам выполнит обрезку и паддинг согласно max_length
        pairs = [(query, self._build_candidate_text(candidate)) for candidate in batch]
        encodings = tokenizer.encode_batch(pairs)

        input_ids = np.asarray([enc.ids for enc in encodings], dtype=np.int64)
        attention_mask = np.asarray([enc.attention_mask for enc in encodings], dtype=np.int64)
        inputs: dict[str, np.ndarray] = {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
        }
        if "token_type_ids" in self._input_names:
            token_type_ids = np.asarray([enc.type_ids for enc in encodings], dtype=np.int64)
            inputs["token_type_ids"] = token_type_ids
        if "position_ids" in self._input_names:
            position_ids = np.asarray(
                [np.arange(len(enc.ids), dtype=np.int64) for enc in encodings],
                dtype=np.int64,
            )
            inputs["position_ids"] = position_ids
        return inputs

    def _infer(self, inputs: Mapping[str, np.ndarray]) -> np.ndarray:
        """Выполняет инференс и возвращает массив оценок."""
        outputs = self._session.run([self._output_name], inputs)
        scores = np.asarray(outputs[0]).reshape(-1)
        if self._normalize:
            scores = 1.0 / (1.0 + np.exp(-scores))
        return scores

    def _build_candidate_text(self, candidate: RetrievalResult) -> str:
        """Добавляет важные метаданные к тексту кандидата для cross-encoder."""
        metadata = candidate.chunk.metadata or {}
        header_parts: list[str] = []

        document_name = self._extract_document_name(metadata)
        if document_name:
            header_parts.append(f"Документ: {document_name}")

        page_name = self._extract_page_name(metadata)
        if page_name:
            header_parts.append(f"Страница: {page_name}")

        header = "\n".join(header_parts)
        body = candidate.chunk.text or ""
        if header:
            return f"{header}\n\n{body}".strip()
        return body

    def _compute_metadata_boost(self, query: str, candidate: RetrievalResult) -> float:
        """Оценивает пересечение токенов запроса и метаданных кандидата."""
        metadata = candidate.chunk.metadata or {}
        meta_tokens = self._collect_metadata_tokens(metadata)
        if not meta_tokens:
            return 0.0
        query_tokens = self._tokenize(query)
        if not query_tokens:
            return 0.0
        overlap = query_tokens & meta_tokens
        return len(overlap) / len(query_tokens)

    def _collect_metadata_tokens(self, metadata: Mapping[str, Any]) -> set[str]:
        """Формирует множество токенов из ключевых полей метаданных."""
        tokens: set[str] = set()
        for value in (
            self._extract_document_name(metadata),
            self._extract_page_name(metadata),
        ):
            if value:
                tokens |= self._tokenize(value)
        return tokens

    def _tokenize(self, text: str) -> set[str]:
        """Разбивает текст на токены, приводя к нижнему регистру."""
        if not text:
            return set()
        return {token for token in re.split(r"[^\w]+", text.lower()) if token}

    def _extract_document_name(self, metadata: Mapping[str, Any]) -> str | None:
        """Возвращает имя документа из блока document.source."""
        document = metadata.get("document") if isinstance(metadata, Mapping) else None
        if not isinstance(document, Mapping):
            return None
        original_basename = document.get("original_basename")
        original_filename = document.get("original_filename")
        for value in (original_basename, original_filename, document.get("filename")):
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None

    def _extract_page_name(self, metadata: Mapping[str, Any]) -> str | None:
        """Читает название страницы из метаданных чанка."""
        if not isinstance(metadata, Mapping):
            return None
        page_name = metadata.get("page_name")
        if isinstance(page_name, str) and page_name.strip():
            return page_name.strip()
        return None

    def _elapsed_ms(self, start_ts: float) -> float:
        """Возвращает прошедшее время в миллисекундах."""
        return (time.perf_counter() - start_ts) * 1000.0

    def _resolve_model_path(self) -> Path:
        """Определяет путь к ONNX-модели."""
        model_dir = self._options.get("model_dir")
        model_filename = self._options.get("model_filename", "model.onnx")
        model_path = Path(model_dir, model_filename) if model_dir else Path(model_filename)

        if not model_path.exists():
            raise FileNotFoundError(
                "Не найден файл модели: {path}. "
                "Убедитесь, что модель предварительно загружена warmup-задачей."
                .format(path=model_path)
            )

        return model_path

    def _load_tokenizer(self) -> _TokenizerBundle:
        """Загружает токенизатор и настраивает паддинг/обрезку."""
        tokenizer_dir = self._options.get("tokenizer_dir")
        tokenizer_filename = self._options.get("tokenizer_filename", "tokenizer.json")
        tokenizer_path = Path(tokenizer_dir, tokenizer_filename) if tokenizer_dir else Path(tokenizer_filename)

        if not tokenizer_path.exists():
            raise FileNotFoundError(
                "Не найден файл токенизатора: {path}. "
                "Убедитесь, что токенизатор предварительно загружен warmup-задачей."
                .format(path=tokenizer_path)
            )

        tokenizer = Tokenizer.from_file(str(tokenizer_path))
        max_length = int(self._options.get("max_length", 512))
        tokenizer.enable_truncation(max_length=max_length)
        tokenizer.enable_padding(length=max_length)

        return _TokenizerBundle(tokenizer=tokenizer, max_length=max_length)

    def _create_session(self, model_path: Path) -> ort.InferenceSession:
        """Создаёт ORT-сессию с учётом выбранного провайдера."""
        providers = self._select_providers()
        sess_options = ort.SessionOptions()
        if self._intra_threads is not None:
            sess_options.intra_op_num_threads = self._intra_threads
        if self._inter_threads is not None:
            sess_options.inter_op_num_threads = self._inter_threads
        graph_level = getattr(ort.GraphOptimizationLevel, str(self._graph_opt_level), None)
        if graph_level is None:
            raise ValueError(f"Некорректный уровень оптимизаций: {self._graph_opt_level}")
        sess_options.graph_optimization_level = graph_level
        sess_options.enable_mem_pattern = bool(self._options.get("enable_mem_pattern", True))
        sess_options.enable_cpu_mem_arena = bool(self._options.get("enable_cpu_mem_arena", True))

        provider_options = None
        if self._provider_options is not None:
            provider_options = [dict(self._provider_options)]

        return ort.InferenceSession(
            model_path.as_posix(),
            sess_options=sess_options,
            providers=providers,
            provider_options=provider_options,
        )

    def _select_providers(self) -> list[str]:
        """Определяет список провайдеров для ORT в зависимости от runtime."""
        runtime = self._runtime or "cpu"
        available = set(ort.get_available_providers())
        if runtime == "cuda":
            if "CUDAExecutionProvider" not in available:
                raise RuntimeError("CUDAExecutionProvider недоступен. Убедитесь в установке onnxruntime-gpu и наличии CUDA.")
            return ["CUDAExecutionProvider", "CPUExecutionProvider"]
        if runtime not in ("cpu", "auto"):
            raise ValueError(f"Неизвестный runtime: {runtime}")
        if "CPUExecutionProvider" not in available:
            raise RuntimeError("CPUExecutionProvider недоступен. Проверьте установку onnxruntime.")
        return ["CPUExecutionProvider"]


__all__ = ["BGEOnnxReranker"]
