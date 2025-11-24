from __future__ import annotations

from typing import Any, Sequence

from config import get_config
from chunk import load_chunker
from core.interfaces import Chunker
from core.types import Chunk, NormalizedDocument


class ChunkerWorker:
    """Воркер для разбиения документов на чанки."""
    def __init__(self, config_path: str | None = None) -> None:
        config = get_config(config_path)
        entry: Any = config.get("chunker", "docling")
        self._chunker: Chunker = load_chunker(entry)

    def process(self, normalized: NormalizedDocument) -> Sequence[Chunk]:
        """Разбивает нормализованный документ на чанки."""
        return self._chunker.build_chunks(normalized)
