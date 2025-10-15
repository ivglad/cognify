from __future__ import annotations

from typing import Any, Sequence

from rag.config import get_config
from rag.plugins import load_chunker
from rag.workers.common import Chunk, Chunker, NormalizedDocument


class ChunkerWorker:
    def __init__(self, config_path: str | None = None) -> None:
        config = get_config(config_path)
        entry: Any = config.get("chunker", "docling")
        self._chunker: Chunker = load_chunker(entry)

    def process(self, normalized: NormalizedDocument) -> Sequence[Chunk]:
        return self._chunker.build_chunks(normalized)
