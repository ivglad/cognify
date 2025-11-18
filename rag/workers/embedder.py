from __future__ import annotations

from typing import Any, Mapping, Sequence

from rag.config import get_config
from rag.embed import load_embedding_provider
from rag.core.interfaces import EmbeddingProvider
from rag.core.types import EmbeddedChunk, Chunk


class EmbedderWorker:
    """Воркер для создания эмбеддингов чанков."""
    def __init__(self, config_path: str | None = None) -> None:
        config = get_config(config_path)
        entry: Any = config.get(
            "embedding_provider",
            {"name": "sentence_transformers"},
        )
        self._provider: EmbeddingProvider = load_embedding_provider(entry)

    def process(self, chunks: Sequence[Chunk]) -> list[EmbeddedChunk]:
        """Создаёт эмбеддинги для последовательности чанков."""
        if not chunks:
            return []

        texts = [chunk.text for chunk in chunks]
        titles: list[str | None] = []
        for chunk in chunks:
            metadata = chunk.metadata or {}
            title = self._select_title(metadata)
            titles.append(title)
        dense_vectors = self._provider.embed_document(texts, titles)
        if len(dense_vectors) != len(chunks):
            raise ValueError("Количество эмбеддингов не совпадает с количеством чанков")

        sparse_vectors = self._provider.embed_sparse(texts)
        sparse_map = list(sparse_vectors) if sparse_vectors is not None else [None] * len(chunks)

        embedded: list[EmbeddedChunk] = []
        for chunk, vector, sparse in zip(chunks, dense_vectors, sparse_map, strict=True):
            embedded.append(EmbeddedChunk(chunk=chunk, vector=vector, sparse_vector=sparse))
        return embedded

    def _select_title(self, metadata: Mapping[str, Any]) -> str | None:
        """Выбирает заголовок из метаданных чанка."""
        tables_block = metadata.get("tables") if metadata else None
        if isinstance(tables_block, list):
            for table in tables_block:
                if not isinstance(table, Mapping):
                    continue
                logical_title = table.get("logical_title")
                if isinstance(logical_title, str) and logical_title.strip():
                    return logical_title.strip()
        for key in ("title", "heading", "label", "name"):
            value = metadata.get(key)
            if isinstance(value, str) and value.strip():
                return value
        return None
