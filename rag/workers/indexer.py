from __future__ import annotations

from typing import Any, Sequence

from rag.config import get_config
from rag.index import load_vector_db_adapter
from rag.core.interfaces import VectorDBAdapter
from rag.core.types import EmbeddedChunk

class IndexerWorker:
    """Воркер для индексации эмбеддингов в векторной базе данных."""
    def __init__(self, config_path: str | None = None) -> None:
        config = get_config(config_path)
        entry: Any = config.get("vector_db", {"name": "qdrant"})
        self._adapter: VectorDBAdapter = load_vector_db_adapter(entry)

    def process(self, embedded: Sequence[EmbeddedChunk]) -> None:
        """Индексирует эмбеддинги в векторной базе данных."""
        if not embedded:
            return
        self._adapter.upsert(embedded)
