from __future__ import annotations

from typing import Any, Iterable, Sequence

import torch
from fastembed import SparseTextEmbedding
from sentence_transformers import SentenceTransformer

from rag.core.interfaces import EmbeddingProvider


class SentenceTransformersEmbeddingProvider(EmbeddingProvider):
    """Провайдер эмбеддингов на основе Sentence Transformers с поддержкой sparse."""
    def __init__(self, options: dict[str, Any] | None = None) -> None:
        opts = dict(options or {})
        model_id = opts.get("model_id", "google/embeddinggemma-300M")
        desired_device = "cuda" if bool(opts.get("use_gpu")) else "cpu"
        device = desired_device
        if desired_device == "cuda" and not torch.cuda.is_available():
            device = "cpu"
        truncate_dim = opts.get("truncate_dim")
        similarity_fn_name = opts.get("similarity_fn_name")
        model_kwargs: dict[str, Any] = {}
        if truncate_dim is not None:
            model_kwargs["truncate_dim"] = int(truncate_dim)
        if similarity_fn_name:
            model_kwargs["similarity_fn_name"] = str(similarity_fn_name)
        try:
            self._model = SentenceTransformer(model_id, device=device, **model_kwargs)
        except Exception:
            if desired_device == "cuda":
                self._model = SentenceTransformer(model_id, device="cpu", **model_kwargs)
            else:
                raise
        self._batch_size = int(opts.get("batch_size", 16))
        self._normalize = bool(opts.get("normalize", True))
        self._use_sparse = bool(opts.get("use_sparse", False))
        self._sparse_model_name = str(opts.get("sparse_model", "Qdrant/bm25"))
        self._sparse_batch_size = int(opts.get("sparse_batch_size", 64))
        self._query_prompt_name = str(opts.get("query_prompt_name", "Retrieval-query"))
        self._document_prompt_name = str(opts.get("document_prompt_name", "Retrieval-document"))
        self._document_prompt_template = str(
            opts.get("document_prompt_template", "title: {title} | text: ")
        )
        self._document_default_title = str(opts.get("document_default_title", "none"))
        self._sparse_model: SparseTextEmbedding | None = None

    def _encode(
        self,
        texts: Sequence[str],
        *,
        prompt_name: str | None = None,
        prompt: str | Sequence[str] | None = None,
    ) -> list[list[float]]:
        """Кодирует тексты в векторы с использованием модели."""
        if not texts:
            return []
        embeddings: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            batch = list(texts[start : start + self._batch_size])
            prompt_batch: str | Sequence[str] | None
            if prompt is None:
                prompt_batch = None
            elif isinstance(prompt, (list, tuple)):
                prompt_batch = prompt[start : start + self._batch_size]
            else:
                prompt_batch = prompt
            vectors = self._model.encode(
                batch,
                normalize_embeddings=self._normalize,
                convert_to_numpy=False,
                convert_to_tensor=False,
                show_progress_bar=False,
                prompt_name=prompt_name,
                prompt=prompt_batch,
            )
            embeddings.extend([list(vec) for vec in vectors])
        return embeddings

    def embed_dense(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        """Создаёт dense-эмбеддинги для текстов."""
        return self._encode(texts)

    def embed_query(self, texts: Sequence[str]) -> Sequence[Sequence[float]]:
        """Создаёт эмбеддинги для поисковых запросов."""
        return self._encode(texts, prompt_name=self._query_prompt_name)

    def embed_document(
        self,
        texts: Sequence[str],
        titles: Iterable[str | None] | None = None,
    ) -> Sequence[Sequence[float]]:
        """Создаёт эмбеддинги для документов с заголовками."""
        prepared_titles = (
            [self._resolve_title(title) for title in titles]
            if titles is not None
            else [self._document_default_title] * len(texts)
        )
        inputs = [
            self._compose_document_input(text, title)
            for text, title in zip(texts, prepared_titles, strict=True)
        ]
        return self._encode(inputs, prompt_name=self._document_prompt_name)

    def _resolve_title(self, title: str | None) -> str:
        """Нормализует заголовок документа."""
        normalized = (title or "").strip()
        return normalized if normalized else self._document_default_title

    def _compose_document_input(self, text: str, title: str) -> str:
        """Формирует входную строку для документа из текста и заголовка."""
        prefix = self._document_prompt_template.format(title=title)
        return f"{prefix}{text}" if prefix else text

    def embed_sparse(self, texts: Sequence[str]) -> Sequence[dict[int, float]] | None:
        """Создаёт sparse-эмбеддинги для текстов."""
        if not self._use_sparse:
            return None
        model = self._get_sparse_model()
        if model is None:
            return None
        embeddings = list(model.embed(list(texts), batch_size=self._sparse_batch_size))
        mappings: list[dict[int, float]] = []
        for embedding in embeddings:
            vector: dict[int, float] = {}
            for index, value in zip(embedding.indices, embedding.values, strict=True):
                vector[int(index)] = float(value)
            mappings.append(vector)
        return mappings

    def _get_sparse_model(self) -> SparseTextEmbedding | None:
        """Получает или создаёт модель sparse-эмбеддингов."""
        if not self._use_sparse:
            return None
        if self._sparse_model is None:
            self._sparse_model = SparseTextEmbedding(
                model_name=self._sparse_model_name,
                batch_size=self._sparse_batch_size,
            )
        return self._sparse_model


def create_embedding_provider(options: dict[str, Any] | None = None) -> SentenceTransformersEmbeddingProvider:
    """Создаёт провайдер эмбеддингов с опциями."""
    return SentenceTransformersEmbeddingProvider(options)
