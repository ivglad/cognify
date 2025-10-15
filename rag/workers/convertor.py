from __future__ import annotations

from typing import Any

from rag.config import get_config
from rag.plugins import load_converter
from rag.workers.common import Converter, DocumentSource, NormalizedDocument


class ConvertorWorker:
    def __init__(self, config_path: str | None = None) -> None:
        config = get_config(config_path)
        entry: Any = config.get("converter", "docling")
        self._converter: Converter = load_converter(entry)

    def process(self, source: DocumentSource) -> NormalizedDocument:
        return self._converter.convert(source)
