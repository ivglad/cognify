from __future__ import annotations

from typing import Any

from rag.config import get_config
from rag.convert import load_converter
from rag.core.interfaces import Converter
from rag.core.types import DocumentSource, NormalizedDocument


class ConvertorWorker:
    """Воркер для конвертации документов в нормализованный формат."""
    def __init__(self, config_path: str | None = None) -> None:
        config = get_config(config_path)
        entry: Any = config.get("converter", "docling")
        self._converter: Converter = load_converter(entry)

    def process(self, source: DocumentSource) -> NormalizedDocument:
        """Конвертирует источник документа в нормализованный формат."""
        return self._converter.convert(source)
