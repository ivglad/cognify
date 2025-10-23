from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Mapping

from urllib.parse import unquote, urlparse

from docling.document_converter import (
    DocumentConverter,
    HTMLFormatOption,
    InputFormat,
    PdfFormatOption,
    WordFormatOption,
)
from docling.datamodel.document import ConversionResult
from docling.pipeline_options import OcrAutoOptions, PdfPipelineOptions
from docling_core.types.doc import PictureItem, TableItem

from rag.workers.common import Converter, DocumentSource, NormalizedDocument


_GRADE_ORDER: list[str] = [
    "VERY_POOR",
    "POOR",
    "FAIR",
    "GOOD",
    "VERY_GOOD",
    "EXCELLENT",
]


class DoclingConverterPlugin(Converter):
    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        self._options = dict(options or {})
        self._max_pages = int(self._options.get("max_pages", 10_000))
        self._max_file_size = int(self._options.get("max_file_size", 4 * 1024 * 1024 * 1024))
        self._min_mean_grade = (str(self._options.get("min_mean_grade") or "").strip() or None)
        self._min_low_grade = (str(self._options.get("min_low_grade") or "").strip() or None)

        self._converter = self._build_converter()

    def _build_converter(self) -> DocumentConverter:
        return DocumentConverter(format_options=self._build_format_options())

    def _build_format_options(self) -> dict[InputFormat, Any]:
        return {
            InputFormat.PDF: PdfFormatOption(pipeline_options=self._build_pdf_options()),
            InputFormat.DOCX: WordFormatOption(),
            InputFormat.HTML: HTMLFormatOption(),
        }

    def _build_pdf_options(self) -> PdfPipelineOptions:
        pdf_options = PdfPipelineOptions()
        pdf_options.do_ocr = True
        pdf_options.ocr_options = self._build_ocr_options()
        pdf_options.do_table_structure = True
        pdf_options.generate_page_images = bool(self._options.get("generate_page_images", False))
        pdf_options.generate_picture_images = bool(self._options.get("generate_picture_images", False))
        if bool(self._options.get("generate_table_images", False)):
            pdf_options.generate_page_images = True
        return pdf_options

    def _build_ocr_options(self) -> OcrAutoOptions:
        langs_config = self._options.get("ocr_langs")
        if isinstance(langs_config, str):
            candidate = [lang.strip() for lang in langs_config.split(",") if lang.strip()]
        elif isinstance(langs_config, Iterable):
            candidate = [str(lang).strip() for lang in langs_config if str(lang).strip()]
        else:
            candidate = []
        ocr_options = OcrAutoOptions()
        if candidate:
            ocr_options.lang = candidate
        return ocr_options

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

    def _evaluate_quality(self, confidence: Mapping[str, Any]) -> dict[str, Any] | None:
        thresholds: dict[str, str] = {}
        if self._min_mean_grade:
            thresholds["min_mean_grade"] = self._min_mean_grade
        if self._min_low_grade:
            thresholds["min_low_grade"] = self._min_low_grade
        if not thresholds:
            return None

        mean_grade = str(confidence.get("mean_grade") or "").upper()
        lowest_grade = str(confidence.get("lowest_grade") or "").upper()

        mean_ok = self._grade_meets_threshold(mean_grade, self._min_mean_grade)
        lowest_ok = self._grade_meets_threshold(lowest_grade, self._min_low_grade)

        details: dict[str, Any] = {
            "mean_grade": mean_grade or None,
            "lowest_grade": lowest_grade or None,
        }
        passed = bool(mean_ok and lowest_ok)
        return {"passed": passed, "thresholds": thresholds, "details": details}

    def _grade_meets_threshold(self, actual: str, required: str | None) -> bool:
        if required is None or required not in _GRADE_ORDER:
            return True
        if actual not in _GRADE_ORDER:
            return False
        return _GRADE_ORDER.index(actual) >= _GRADE_ORDER.index(required)

    def _extract_origin(self, result: ConversionResult) -> dict[str, Any] | None:
        origin = getattr(result.document, "origin", None)
        if origin is None:
            return None
        origin_dict: dict[str, Any] = {}
        for field_name in ("mimetype", "filename", "uri"):
            value = getattr(origin, field_name, None)
            if value is not None:
                origin_dict[field_name] = value
        return origin_dict or None

    def _collect_assets(self, result: ConversionResult) -> tuple[int, list[dict[str, Any]]]:
        document = getattr(result, "document", None)
        if document is None or not hasattr(document, "iterate_items"):
            return 0, []

        page_sizes = self._build_page_size_index(result)
        total_items = 0
        assets: list[dict[str, Any]] = []
        for element, _level in document.iterate_items():
            total_items += 1
            if isinstance(element, (PictureItem, TableItem)):
                asset = self._build_asset_entry(element, document, page_sizes)
                if asset:
                    assets.append(asset)
        return total_items, assets

    def _build_asset_entry(
        self,
        element: Any,
        document: Any,
        page_sizes: dict[int, tuple[float, float]],
    ) -> dict[str, Any] | None:
        asset: dict[str, Any] = {"type": element.__class__.__name__}
        resource_uri = getattr(element, "resource_uri", None)
        if resource_uri:
            asset["uri"] = resource_uri

        page_num, bbox, coord_origin = self._first_provenance(element)
        if page_num is not None:
            asset["page"] = page_num
        if bbox is not None:
            asset["bbox"] = bbox
            normalized_bbox = self._normalize_bbox(bbox, page_num, coord_origin, page_sizes)
            if normalized_bbox is not None:
                asset["bbox_norm"] = normalized_bbox
            if coord_origin:
                asset["bbox_origin"] = coord_origin

        caption = self._safe_caption(element, document)
        if caption:
            asset["caption"] = caption

        if isinstance(element, TableItem):
            headers = self._extract_table_headers(element)
            if headers:
                asset["headers"] = headers

        return asset

    def _first_provenance(self, element: Any) -> tuple[int | None, list[float] | None, str | None]:
        provenance = getattr(element, "prov", None)
        if not isinstance(provenance, list) or not provenance:
            return None, None, None
        prov_entry = provenance[0]
        if not isinstance(prov_entry, dict):
            return None, None, None
        page = prov_entry.get("page") or prov_entry.get("page_no")
        page_num = int(page) if isinstance(page, int) else None
        bbox = self._to_xyxy(prov_entry.get("bbox"))
        coord_origin = prov_entry.get("coord_origin")
        if isinstance(coord_origin, str):
            coord_origin = coord_origin.upper()
        else:
            coord_origin = None
        return page_num, bbox, coord_origin

    def _safe_caption(self, element: Any, document: Any) -> str | None:
        if not hasattr(element, "caption_text"):
            return None
        try:
            caption = element.caption_text(document)  # type: ignore[attr-defined]
        except Exception:
            return None
        if isinstance(caption, str):
            stripped = caption.strip()
            if stripped:
                return stripped
        return None

    def _extract_table_headers(self, table: TableItem) -> list[str] | None:
        data = getattr(table, "data", None)
        if data is None:
            return None
        grid = getattr(data, "grid", None)
        if not grid or not isinstance(grid, list) or not grid[0]:
            return None
        headers = [getattr(cell, "text", "").strip() for cell in grid[0]]
        filtered = [header for header in headers if header]
        return filtered or None

    def _to_xyxy(self, box: Any) -> list[float] | None:
        if isinstance(box, dict):
            keys = set(box.keys())
            if {"xmin", "ymin", "xmax", "ymax"}.issubset(keys):
                return [float(box[key]) for key in ("xmin", "ymin", "xmax", "ymax")]
            if {"x", "y", "w", "h"}.issubset(keys):
                x0 = float(box["x"])
                y0 = float(box["y"])
                x1 = x0 + float(box["w"])
                y1 = y0 + float(box["h"])
                return [x0, y0, x1, y1]
            if {"l", "t", "r", "b"}.issubset(keys):
                return [float(box["l"]), float(box["t"]), float(box["r"]), float(box["b"])]
            nested = box.get("bbox")
            if isinstance(nested, (list, tuple)) and len(nested) == 4:
                return [float(value) for value in nested]
        if isinstance(box, (list, tuple)) and len(box) == 4:
            return [float(value) for value in box]
        return None

    def _normalize_bbox(
        self,
        bbox: list[float],
        page_num: int | None,
        coord_origin: str | None,
        page_sizes: dict[int, tuple[float, float]],
    ) -> list[float] | None:
        if page_num is None:
            return None
        dimensions = page_sizes.get(page_num)
        if not dimensions:
            return None
        width, height = dimensions
        if width <= 0 or height <= 0:
            return None

        x0, y0, x1, y1 = bbox
        if coord_origin == "BOTTOMLEFT":
            y0, y1 = height - y1, height - y0

        x0_norm = x0 / width
        y0_norm = y0 / height
        x1_norm = x1 / width
        y1_norm = y1 / height

        normalized = [
            max(0.0, min(1.0, value))
            for value in (x0_norm, y0_norm, x1_norm, y1_norm)
        ]
        if normalized[2] <= normalized[0] or normalized[3] <= normalized[1]:
            return None
        return normalized

    def _build_page_size_index(
        self,
        result: ConversionResult,
    ) -> dict[int, tuple[float, float]]:
        pages = getattr(result, "pages", None)
        if not pages:
            return {}

        sizes: dict[int, tuple[float, float]] = {}
        for page in pages:
            page_no = getattr(page, "page_no", None)
            if not isinstance(page_no, int):
                continue
            size = getattr(page, "size", None)
            dimensions = self._extract_size(size)
            if dimensions:
                sizes[page_no] = dimensions
        return sizes

    def _extract_size(self, size: Any) -> tuple[float, float] | None:
        if size is None:
            return None
        width = self._first_float(size, ("width", "w", "x"))
        height = self._first_float(size, ("height", "h", "y"))
        if width is None or height is None:
            return None
        return width, height

    def _first_float(self, obj: Any, candidates: tuple[str, ...]) -> float | None:
        for attr in candidates:
            if hasattr(obj, attr):
                value = getattr(obj, attr)
                if value is None:
                    continue
                try:
                    return float(value)
                except (TypeError, ValueError):
                    continue
        return None

    def convert(self, source: DocumentSource) -> NormalizedDocument:
        result = self._convert(source.uri)
        metadata = self._build_metadata(result, source)

        total_items, assets = self._collect_assets(result)
        if total_items:
            metadata["items_count"] = total_items

        return NormalizedDocument(
            document_id=source.document_id,
            tenant_id=source.tenant_id,
            content=result.document,
            metadata=metadata,
            assets=assets,
        )

    def _build_metadata(
        self,
        result: ConversionResult,
        source: DocumentSource,
    ) -> dict[str, Any]:
        metadata: dict[str, Any] = {
            "status": result.status.value,
            "errors": [error.error_message for error in result.errors],
        }

        source_meta = dict(source.metadata or {})
        for key, value in source_meta.items():
            metadata.setdefault(key, value)

        if result.confidence is not None:
            confidence_dict = result.confidence.model_dump()
            metadata["confidence"] = confidence_dict
            quality_report = self._evaluate_quality(confidence_dict)
            if quality_report is not None:
                metadata["quality"] = quality_report

        pages_count = len(getattr(result, "pages", []) or [])
        if pages_count:
            metadata["pages_count"] = pages_count

        origin_metadata = self._extract_origin(result)
        if origin_metadata:
            metadata["origin"] = origin_metadata

        return metadata
