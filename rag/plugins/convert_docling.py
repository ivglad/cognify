from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from urllib.parse import unquote, urlparse

from docling.document_converter import DocumentConverter
from docling.datamodel.document import ConversionResult
from docling_core.types.doc import PictureItem, TableItem

from rag.workers.common import Converter, DocumentSource, NormalizedDocument


class DoclingConverterPlugin(Converter):
    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        self._options = dict(options or {})
        self._converter = DocumentConverter()
        self._max_pages = int(self._options.get("max_pages", 10_000))
        self._max_file_size = int(self._options.get("max_file_size", 4 * 1024 * 1024 * 1024))

    def _convert(self, uri: str) -> ConversionResult:
        parsed_uri = urlparse(uri)
        if parsed_uri.scheme in ("http", "https"):
            return self._converter.convert(
                uri,
                max_num_pages=self._max_pages,
                max_file_size=self._max_file_size,
            )

        if parsed_uri.scheme == "file":
            path = Path(unquote(parsed_uri.path))
        else:
            path = Path(uri)
        if not path.exists():
            raise FileNotFoundError(f"Не удалось найти документ по пути: {uri}")
        return self._converter.convert(
            path,
            max_num_pages=self._max_pages,
            max_file_size=self._max_file_size,
        )

    def convert(self, source: DocumentSource) -> NormalizedDocument:
        result = self._convert(source.uri)
        metadata: dict[str, Any] = {
            "status": result.status.value,
            "errors": [error.error_message for error in result.errors],
        }
        if result.confidence is not None:
            metadata["confidence"] = result.confidence.model_dump()

        # Дополняем метаданными источника (в т.ч. original_filename)
        src_meta = dict(source.metadata or {})
        for key, value in src_meta.items():
            metadata.setdefault(key, value)

        assets = []
        for element, _level in result.document.iterate_items():
            if isinstance(element, (PictureItem, TableItem)):
                resource_uri = getattr(element, "resource_uri", None)
                if resource_uri:
                    assets.append({"type": element.__class__.__name__, "uri": resource_uri})

        return NormalizedDocument(
            document_id=source.document_id,
            tenant_id=source.tenant_id,
            content=result.document,
            metadata=metadata,
            assets=assets,
        )
