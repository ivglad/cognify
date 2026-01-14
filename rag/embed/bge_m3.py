"""Провайдер эмбеддингов на основе модели BAAI/bge-m3."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

import torch
from FlagEmbedding import BGEM3FlagModel
from loguru import logger

from core.interfaces import EmbeddingProvider


class BGEM3EmbeddingProvider(EmbeddingProvider):
    """
    Провайдер эмбеддингов на основе модели BAAI/bge-m3.

    BGE-M3 поддерживает три типа эмбеддингов:
    - Dense: плотные векторы размерностью 1024
    - Sparse: лексические веса (lexical weights) для гибридного поиска
    - ColBERT: multi-vector представления (не используется)

    Sparse эмбеддинги BGE-M3 заменяют BM25 и обеспечивают лучшее качество
    за счёт совместного обучения с dense эмбеддингами.
    """

    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        """
        Инициализирует провайдер BGE-M3.

        Args:
            options: Параметры конфигурации:
                - model_id: идентификатор модели (по умолчанию BAAI/bge-m3)
                - use_fp16: использовать FP16 для ускорения (по умолчанию True)
                - device: устройство cuda/cpu (по умолчанию cuda если доступно)
                - batch_size: размер батча (по умолчанию 12)
                - max_length: максимальная длина текста в токенах (по умолчанию 8192)
        """
        opts = dict(options or {})

        self._model_id = str(opts.get("model_id", "BAAI/bge-m3"))
        self._use_fp16 = bool(opts.get("use_fp16", True))
        self._device = str(opts.get("device", "cuda" if torch.cuda.is_available() else "cpu"))
        self._batch_size = int(opts.get("batch_size", 12))
        self._max_length = int(opts.get("max_length", 8192))

        # Настройки для документов
        self._document_default_title = str(opts.get("document_default_title", ""))
        self._document_prompt_template = str(opts.get("document_prompt_template", ""))

        logger.info(
            "Инициализация BGE-M3",
            model_id=self._model_id,
            device=self._device,
            use_fp16=self._use_fp16,
        )

        # Получаем путь из кэша для работы в offline-режиме (избегаем сетевых проверок)
        try:
            from huggingface_hub import snapshot_download
            model_path = snapshot_download(
                repo_id=self._model_id,
                local_files_only=True,
            )
            logger.info(f"Модель найдена в кэше: {model_path}")
            self._model_id = model_path
        except Exception as e:
            logger.warning(f"Не удалось найти модель в кэше: {e}")

        # Инициализация модели (use_fp16 значительно ускоряет инференс на GPU)
        # Передаем local_files_only=True через kwargs, чтобы запретить сетевые запросы
        self._model = BGEM3FlagModel(
            self._model_id,
            use_fp16=self._use_fp16,
            device=self._device,
            local_files_only=True,
        )

        # Кэшируем vocab для быстрой конвертации sparse токенов
        self._vocab: dict[str, int] = self._model.tokenizer.get_vocab()

        logger.info(
            "BGE-M3 инициализирован",
            vocab_size=len(self._vocab),
            batch_size=self._batch_size,
            max_length=self._max_length,
        )

    def embed_dense(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        """Создаёт dense эмбеддинги для текстов."""
        result = self._encode(texts, return_dense=True, return_sparse=False)
        return [list(v) for v in result["dense_vecs"]]

    def embed_query(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        """Создаёт эмбеддинги для поисковых запросов."""
        # BGE-M3 не требует специальных инструкций для запросов
        return self.embed_dense(texts)

    def embed_document(
        self,
        texts: Sequence[str],
        titles: Sequence[str | None] | None = None,
    ) -> Sequence[Sequence[float]]:
        """Создаёт эмбеддинги для документов с опциональными заголовками."""
        if titles is not None:
            # Формируем входные данные с заголовками если они переданы
            inputs = [
                self._compose_document_input(text, self._resolve_title(title))
                for text, title in zip(texts, titles, strict=True)
            ]
        else:
            inputs = list(texts)

        return self.embed_dense(inputs)

    def embed_sparse(self, texts: Sequence[str]) -> Sequence[dict[int, float]] | None:
        """
        Создаёт sparse эмбеддинги (лексические веса) для текстов.

        BGE-M3 возвращает лексические веса как dict[str, float], где ключи — токены.
        Конвертируем их в dict[int, float] с ID токенов для Qdrant.
        """
        result = self._encode(texts, return_dense=False, return_sparse=True)
        lexical_weights = result["lexical_weights"]

        mappings: list[dict[int, float]] = []
        for weight_dict in lexical_weights:
            vector: dict[int, float] = {}
            for token, weight in weight_dict.items():
                # Используем vocab напрямую для быстрой конвертации
                token_id = self._vocab.get(token)
                if token_id is not None:
                    vector[token_id] = float(weight)
            mappings.append(vector)

        return mappings

    def close(self) -> None:
        """Освобождает ресурсы модели."""
        # FlagEmbedding не требует явного закрытия,
        # но метод добавлен для совместимости интерфейса
        pass

    def _encode(
        self,
        texts: Sequence[str],
        return_dense: bool = True,
        return_sparse: bool = False,
    ) -> dict[str, list[Any]]:
        """
        Внутренний метод кодирования текстов батчами.

        Args:
            texts: Последовательность текстов для кодирования
            return_dense: Вернуть dense эмбеддинги
            return_sparse: Вернуть sparse эмбеддинги (лексические веса)

        Returns:
            Словарь с ключами dense_vecs и lexical_weights
        """
        if not texts:
            return {"dense_vecs": [], "lexical_weights": []}

        all_dense: list[Any] = []
        all_sparse: list[Any] = []

        # Обработка батчами для оптимального использования памяти
        for start in range(0, len(texts), self._batch_size):
            batch = list(texts[start : start + self._batch_size])

            output = self._model.encode(
                batch,
                batch_size=len(batch),
                max_length=self._max_length,
                return_dense=return_dense,
                return_sparse=return_sparse,
                return_colbert_vecs=False,
            )

            if return_dense:
                all_dense.extend(output["dense_vecs"])
            if return_sparse:
                all_sparse.extend(output["lexical_weights"])

        return {"dense_vecs": all_dense, "lexical_weights": all_sparse}

    def _resolve_title(self, title: str | None) -> str:
        """Нормализует заголовок документа."""
        normalized = (title or "").strip()
        return normalized if normalized else self._document_default_title

    def _compose_document_input(self, text: str, title: str) -> str:
        """Формирует входную строку для документа с заголовком."""
        if not self._document_prompt_template or not title:
            return text
        prefix = self._document_prompt_template.format(title=title)
        return f"{prefix}{text}"
