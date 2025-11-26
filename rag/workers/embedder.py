"""Воркер для создания эмбеддингов чанков."""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from config import get_config
from embed import load_embedding_provider
from core.interfaces import EmbeddingProvider
from core.types import EmbeddedChunk, Chunk


class EmbedderWorker:
    """
    Воркер для создания эмбеддингов чанков.

    Использует HTTP-клиент для запросов к API, где загружена модель BGE-M3.
    """

    def __init__(self, config_path: str | None = None) -> None:
        """
        Инициализирует воркер эмбеддингов.

        Args:
            config_path: Путь к файлу конфигурации
        """
        config = get_config(config_path)

        # Используем worker_embedding_provider (HTTP клиент к API)
        entry: Any = config.get("worker_embedding_provider")
        if entry is None:
            raise ValueError(
                "Отсутствует конфигурация worker_embedding_provider. "
                "Воркер должен использовать HTTP-клиент для запросов к API."
            )

        self._provider: EmbeddingProvider = load_embedding_provider(entry)

    def process(self, chunks: Sequence[Chunk]) -> list[EmbeddedChunk]:
        """Создаёт эмбеддинги для последовательности чанков."""
        if not chunks:
            return []

        dense_inputs: list[str] = [chunk.text for chunk in chunks]
        dense_titles: list[str | None] = []
        sparse_inputs: list[str] = []
        for chunk in chunks:
            metadata = chunk.metadata or {}
            dense_titles.append(self._build_dense_title(metadata))
            sparse_inputs.append(self._build_sparse_input(chunk.text, metadata))

        dense_vectors = self._provider.embed_document(dense_inputs, dense_titles)
        if len(dense_vectors) != len(chunks):
            raise ValueError("Количество эмбеддингов не совпадает с количеством чанков")

        sparse_vectors = self._provider.embed_sparse(sparse_inputs)
        sparse_map = list(sparse_vectors) if sparse_vectors is not None else [None] * len(chunks)

        embedded: list[EmbeddedChunk] = []
        for chunk, vector, sparse in zip(chunks, dense_vectors, sparse_map, strict=True):
            embedded.append(EmbeddedChunk(chunk=chunk, vector=vector, sparse_vector=sparse))
        return embedded

    def _build_dense_title(self, metadata: Mapping[str, Any]) -> str | None:
        """Формирует заголовок для dense-эмбеддинга из ключевых метаданных."""
        parts: list[str] = []
        original_basename = self._extract_document_field(metadata, "original_basename")
        original_filename = self._extract_document_field(metadata, "original_filename")
        page_name = self._extract_page_name(metadata)

        if original_basename:
            parts.append(original_basename)
        elif original_filename:
            parts.append(original_filename)
        if page_name:
            parts.append(page_name)

        if not parts:
            fallback = self._extract_generic_title(metadata)
            return fallback
        return " • ".join(parts)

    def _build_sparse_input(self, text: str, metadata: Mapping[str, Any]) -> str:
        """Обогащает текст для sparse-эмбеддинга важными метаданными."""
        tokens: list[str] = []
        original_basename = self._extract_document_field(metadata, "original_basename")
        original_filename = self._extract_document_field(metadata, "original_filename")
        page_name = self._extract_page_name(metadata)

        for value in (original_basename, original_filename, page_name):
            if value:
                tokens.append(value)

        if not tokens:
            return text
        meta_prefix = " ".join(tokens)
        return f"{meta_prefix} {text}".strip()

    def _extract_document_field(self, metadata: Mapping[str, Any], field: str) -> str | None:
        """Возвращает строковое поле документа из блока metadata.document.source."""
        document = metadata.get("document") if isinstance(metadata, Mapping) else None
        if not isinstance(document, Mapping):
            return None
        value = document.get(field)
        if isinstance(value, str):
            value = value.strip()
        return value or None

    def _extract_page_name(self, metadata: Mapping[str, Any]) -> str | None:
        """Возвращает название страницы документа."""
        page_name = metadata.get("page_name") if isinstance(metadata, Mapping) else None
        if isinstance(page_name, str) and page_name.strip():
            return page_name.strip()
        return None

    def _extract_generic_title(self, metadata: Mapping[str, Any]) -> str | None:
        """Ищет общий заголовок в стандартных полях метаданных."""
        value = metadata.get("title") if isinstance(metadata, Mapping) else None
        if isinstance(value, str) and value.strip():
            return value.strip()
        return None
