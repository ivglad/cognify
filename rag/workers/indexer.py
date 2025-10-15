from __future__ import annotations

from typing import Any, Sequence

from rag.adapters import load_vector_db_adapter
from rag.config import get_config
from rag.workers.common import EmbeddedChunk, VectorDBAdapter


class IndexerWorker:
    def __init__(self, config_path: str | None = None) -> None:
        config = get_config(config_path)
        entry: Any = config.get("vector_db", {"name": "qdrant"})
        self._adapter: VectorDBAdapter = load_vector_db_adapter(entry)

    def process(self, embedded: Sequence[EmbeddedChunk]) -> None:
        if not embedded:
            return
        self._adapter.upsert(embedded)
