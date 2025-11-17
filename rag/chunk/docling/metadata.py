from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

from docling_core.transforms.chunker.base import BaseChunk
from docling_core.types.doc.document import (
    DocItem,
    DocumentOrigin,
    GroupItem,
    GroupLabel,
    SectionHeaderItem,
    TableItem,
)

from rag.core.types import NormalizedDocument


class ChunkMetadataBuilder:
    """Формирует метаданные для Docling-чанков."""

    def build(self, normalized: NormalizedDocument, dl_chunk: BaseChunk) -> dict[str, Any]:
        """Собирает метаданные для одного чанка."""
        doc = normalized.content
        meta: Any | None = getattr(dl_chunk, "meta", None)
        doc_items: list[DocItem] = list(getattr(meta, "doc_items", []) or [])
        if not doc_items:
            return {}

        table_item = self._find_table_item(doc_items)
        chunk_meta: dict[str, Any] = {}

        document_info = self._collect_document_info(normalized, doc, meta)
        if document_info:
            chunk_meta["document"] = document_info

        pages_all, page_primary, bbox_by_page = self._collect_page_positions(doc_items)
        if pages_all:
            chunk_meta["pages_all"] = pages_all
        if page_primary is not None:
            chunk_meta["page_primary"] = page_primary
        chunk_bboxes = self._format_chunk_bboxes(bbox_by_page)
        if chunk_bboxes:
            chunk_meta["chunk_bboxes"] = chunk_bboxes

        headings, section_info, sheet_info = self._collect_structure_details(meta, doc, doc_items)
        if headings:
            chunk_meta["headings"] = headings
        if section_info:
            chunk_meta["section"] = section_info
        if sheet_info:
            chunk_meta["sheet"] = sheet_info

        is_table = bool(table_item)
        chunk_meta["is_table"] = is_table
        if table_item:
            table_info = self._collect_table_info(doc, table_item, bbox_by_page)
            if table_info:
                chunk_meta["table"] = table_info

        items_summary = self._summarize_items(doc_items)
        if items_summary:
            chunk_meta["items"] = items_summary

        return chunk_meta

    def _collect_document_info(
        self,
        normalized: NormalizedDocument,
        doc: Any,
        meta: Any | None,
    ) -> dict[str, Any] | None:
        """Готовит информацию о документе и источнике."""
        info: dict[str, Any] = {"id": normalized.document_id}
        doc_name = getattr(doc, "name", None)
        origin: DocumentOrigin | None = None
        if meta and getattr(meta, "origin", None):
            origin = meta.origin
        elif doc is not None and getattr(doc, "origin", None):
            origin = doc.origin

        metadata = normalized.metadata or {}
        original_filename: str | None = None
        original_basename: str | None = None
        fallback_title = None
        if isinstance(metadata, dict):
            metadata_dict = dict(metadata)
            fallback_title = metadata_dict.get("title")
            raw_original_filename = metadata_dict.get("original_filename")
            if isinstance(raw_original_filename, str) and raw_original_filename.strip():
                original_filename = raw_original_filename.strip()
            raw_original_basename = metadata_dict.get("original_basename")
            if isinstance(raw_original_basename, str) and raw_original_basename.strip():
                original_basename = raw_original_basename.strip()
        source_block: dict[str, Any] = {}
        if origin is not None:
            filename = getattr(origin, "filename", None)
            if filename:
                source_block["filename"] = filename
            mimetype = getattr(origin, "mimetype", None)
            if mimetype:
                source_block["mimetype"] = mimetype
            uri = getattr(origin, "uri", None)
            if uri:
                source_block["uri"] = str(uri)
            binary_hash = getattr(origin, "binary_hash", None)
            if binary_hash is not None:
                source_block["binary_hash"] = str(binary_hash)
        if doc is not None and hasattr(doc, "pages"):
            try:
                source_block["page_count"] = len(getattr(doc, "pages"))
            except Exception:  # noqa: BLE001
                pass

        if original_filename is None and origin is not None:
            origin_filename = getattr(origin, "filename", None)
            if isinstance(origin_filename, str) and origin_filename.strip():
                original_filename = origin_filename.strip()

        if original_basename is None and original_filename:
            try:
                original_basename = Path(original_filename).stem
            except Exception:  # noqa: BLE001
                original_basename = None

        preferred_name = (
            original_basename
            or doc_name
            or (source_block.get("filename") if source_block else None)
        )
        if not preferred_name:
            preferred_name = fallback_title or normalized.document_id

        if original_filename:
            source_block["original_filename"] = original_filename

        if source_block:
            info["source"] = source_block
        return info

    def _collect_page_positions(
        self,
        doc_items: list[DocItem],
    ) -> tuple[list[int] | None, int | None, dict[int, dict[str, float]] | None]:
        """Возвращает страницы и агрегированный bbox по ним."""
        if not doc_items:
            return None, None, None

        page_counts: dict[int, int] = defaultdict(int)
        bbox_by_page: dict[int, dict[str, float]] = {}

        for item in doc_items:
            for prov in getattr(item, "prov", None) or []:
                page_no = getattr(prov, "page_no", None)
                if page_no is None:
                    continue
                bbox = self._normalize_bbox(getattr(prov, "bbox", None))
                page_counts[page_no] += 1
                bbox_by_page[page_no] = self._merge_bbox(bbox_by_page.get(page_no), bbox)

        if not page_counts:
            return None, None, bbox_by_page or None

        sorted_pages = sorted(page_counts)
        primary_page = max(page_counts.items(), key=lambda kv: kv[1])[0]
        return sorted_pages, primary_page, bbox_by_page or None

    def _collect_structure_details(
        self,
        meta: Any | None,
        doc: Any,
        doc_items: list[DocItem],
    ) -> tuple[list[str] | None, dict[str, Any] | None, dict[str, Any] | None]:
        """Определяет заголовки, секцию и лист."""
        headings = list(getattr(meta, "headings", None) or [])
        section = self._find_section_heading(doc, doc_items)
        if headings and section is None:
            section = {"title": headings[-1], "path": headings}
        sheet = self._find_sheet_info(doc, doc_items)
        return (headings or None, section, sheet)

    def _collect_table_info(
        self,
        doc: Any,
        table_item: TableItem,
        bbox_by_page: dict[int, dict[str, float]] | None,
    ) -> dict[str, Any] | None:
        """Готовит блок с информацией по таблице."""
        table_info: dict[str, Any] = {
            "ref": getattr(table_item, "self_ref", None),
            "page_numbers": self._extract_pages_from_items([table_item]),
        }
        if doc is not None:
            try:
                caption = table_item.caption_text(doc)
            except Exception:  # noqa: BLE001
                caption = None
            if caption:
                table_info["caption"] = caption

        header_rows = self._extract_table_header_rows(table_item)
        if header_rows:
            table_info["header_rows"] = header_rows
            header_text = self._build_markdown_table_header(header_rows)
            if header_text:
                table_info["header_markdown"] = header_text

        row_range = self._estimate_table_row_range(table_item, bbox_by_page)
        if row_range:
            table_info["row_range"] = row_range

        return table_info

    def _summarize_items(self, doc_items: list[DocItem]) -> list[dict[str, Any]]:
        """Возвращает компактное описание DocItem."""
        summaries: list[dict[str, Any]] = []
        for order, item in enumerate(doc_items):
            summary: dict[str, Any] = {
                "ref": getattr(item, "self_ref", None),
                "label": getattr(item, "label", None),
                "order": order,
            }
            prov_list = getattr(item, "prov", None) or []
            if prov_list:
                first_prov = prov_list[0]
                summary["page"] = getattr(first_prov, "page_no", None)
                bbox = self._normalize_bbox(getattr(first_prov, "bbox", None))
                if bbox:
                    summary["bbox"] = bbox
                charspan = getattr(first_prov, "charspan", None)
                if isinstance(charspan, tuple):
                    summary["charspan"] = list(charspan)
                elif charspan is not None:
                    summary["charspan"] = charspan
            summaries.append({k: v for k, v in summary.items() if v is not None})
        return summaries

    def _find_table_item(self, doc_items: list[DocItem]) -> TableItem | None:
        """Ищет TableItem среди doc_items."""
        for item in doc_items:
            if isinstance(item, TableItem):
                return item
        return None

    def _find_sheet_info(self, doc: Any, doc_items: list[DocItem]) -> dict[str, Any] | None:
        """Определяет лист/слайд, к которому относится чанк."""
        if doc is None:
            return None
        for item in doc_items:
            for ancestor in self._iter_item_ancestors(doc, item):
                if isinstance(ancestor, GroupItem) and ancestor.label in {
                    GroupLabel.SHEET,
                    GroupLabel.SLIDE,
                }:
                    sheet_name = getattr(ancestor, "name", None) or "Лист"
                    return {
                        "name": sheet_name,
                        "label": (
                            ancestor.label.value
                            if hasattr(ancestor.label, "value")
                            else str(ancestor.label)
                        ),
                        "ref": getattr(ancestor, "self_ref", None),
                    }
        return None

    def _find_section_heading(self, doc: Any, doc_items: list[DocItem]) -> dict[str, Any] | None:
        """Возвращает ближайший заголовок секции."""
        header = next((item for item in doc_items if isinstance(item, SectionHeaderItem)), None)
        if header is None and doc is not None:
            for item in doc_items:
                for ancestor in self._iter_item_ancestors(doc, item):
                    if isinstance(ancestor, SectionHeaderItem):
                        header = ancestor
                        break
                if header:
                    break
        if header is None:
            return None
        return {
            "title": getattr(header, "text", None),
            "level": getattr(header, "level", None),
            "ref": getattr(header, "self_ref", None),
        }

    def _iter_item_ancestors(self, doc: Any, item: DocItem, limit: int = 20) -> Iterable[Any]:
        """Итерирует родителей элемента через RefItem."""
        parent = getattr(item, "parent", None)
        steps = 0
        while parent is not None and steps < limit:
            steps += 1
            resolver = getattr(parent, "resolve", None)
            if resolver is None:
                break
            try:
                resolved = resolver(doc)
            except Exception:  # noqa: BLE001
                break
            if resolved is None:
                break
            yield resolved
            parent = getattr(resolved, "parent", None)

    def _extract_table_header_rows(self, table_item: TableItem) -> list[dict[str, Any]]:
        """Ищет строки, отмеченные как заголовочные."""
        data = getattr(table_item, "data", None)
        grid = getattr(data, "grid", None)
        if not grid:
            return []
        header_rows: list[dict[str, Any]] = []
        for row_idx, row in enumerate(grid):
            row_cells = list(row or [])
            if not row_cells:
                continue
            has_header_flag = any(
                getattr(cell, "column_header", False)
                or getattr(cell, "row_header", False)
                or getattr(cell, "row_section", False)
                for cell in row_cells
            )
            if not has_header_flag and row_idx > 0:
                continue
            cells = [
                (getattr(cell, "text", "") or "").strip()
                for cell in row_cells
            ]
            if not any(cells):
                continue
            header_rows.append({"index": row_idx, "cells": cells})
        return header_rows

    def _build_markdown_table_header(self, header_rows: list[dict[str, Any]]) -> str | None:
        """Формирует markdown-заголовок таблицы."""
        if not header_rows:
            return None
        markdown_lines: list[str] = []
        first_row_cells = [cell for cell in header_rows[0]["cells"] if cell]
        if not first_row_cells:
            return None

        markdown_lines.append(self._format_markdown_row(first_row_cells))
        separator = self._build_markdown_separator(len(first_row_cells))
        if separator:
            markdown_lines.append(separator)

        for row in header_rows[1:]:
            row_cells = [cell for cell in row["cells"] if cell]
            if row_cells:
                markdown_lines.append(self._format_markdown_row(row_cells))

        return "\n".join(markdown_lines)

    def _format_markdown_row(self, cells: list[str]) -> str:
        """Возвращает строку markdown-таблицы."""
        sanitized = [cell if cell else " " for cell in cells]
        return f"| {' | '.join(sanitized)} |"

    def _build_markdown_separator(self, col_count: int) -> str | None:
        """Создаёт разделитель между шапкой и телом таблицы."""
        if col_count <= 0:
            return None
        return f"| {' | '.join(['---'] * col_count)} |"

    def _format_chunk_bboxes(
        self,
        bbox_by_page: dict[int, dict[str, float]] | None,
    ) -> list[dict[str, Any]] | None:
        """Готовит список bbox по страницам."""
        if not bbox_by_page:
            return None
        bboxes: list[dict[str, Any]] = []
        for page, bbox in sorted(bbox_by_page.items()):
            if not bbox:
                continue
            bboxes.append({"page": page, "bbox": bbox})
        return bboxes or None

    def _estimate_table_row_range(
        self,
        table_item: TableItem,
        bbox_by_page: dict[int, dict[str, float]] | None,
    ) -> list[int] | None:
        """Оценивает диапазон строк таблицы, попавших в чанк."""
        data = getattr(table_item, "data", None)
        if data is None:
            return None
        bbox_source = getattr(data, "get_row_bounding_boxes", None)
        if not callable(bbox_source):
            return None
        try:
            row_bboxes = bbox_source()
        except Exception:  # noqa: BLE001
            return None
        if not row_bboxes:
            return None

        chunk_bboxes = list((bbox_by_page or {}).values())
        matched_rows: list[int] = []
        items = (
            row_bboxes.items()
            if isinstance(row_bboxes, dict)
            else enumerate(row_bboxes)
        )
        for row_idx, bbox in items:
            bbox_norm = self._normalize_bbox(bbox)
            if not bbox_norm:
                continue
            if any(self._bbox_intersects(bbox_norm, chunk_bbox) for chunk_bbox in chunk_bboxes if chunk_bbox):
                matched_rows.append(int(row_idx))
        if matched_rows:
            matched_rows.sort()
            return [matched_rows[0], matched_rows[-1]]
        row_count = getattr(data, "num_rows", None)
        if isinstance(row_count, int) and row_count > 0:
            return [0, row_count - 1]
        return None

    def _extract_pages_from_items(self, items: Iterable[DocItem]) -> list[int]:
        """Возвращает отсортированный набор страниц."""
        pages: set[int] = set()
        for item in items:
            for prov in getattr(item, "prov", None) or []:
                page_no = getattr(prov, "page_no", None)
                if page_no is not None:
                    pages.add(int(page_no))
        return sorted(pages)

    def _normalize_bbox(self, bbox: Any) -> dict[str, float] | None:
        """Преобразует BoundingBox Docling в словарь."""
        if bbox is None:
            return None
        if hasattr(bbox, "model_dump"):
            data = bbox.model_dump(mode="json", exclude_none=True)
        else:
            keys = ("l", "t", "r", "b", "width", "height")
            data = {key: getattr(bbox, key, None) for key in keys if getattr(bbox, key, None) is not None}
            origin = getattr(bbox, "coord_origin", None)
            if origin is not None:
                data["coord_origin"] = getattr(origin, "value", str(origin))
        normalized: dict[str, float] = {}
        for key, value in data.items():
            if value is None:
                continue
            try:
                normalized[key] = float(value)
            except (TypeError, ValueError):
                normalized[key] = value  # type: ignore[assignment]
        return normalized or None

    def _merge_bbox(
        self,
        bbox_a: dict[str, float] | None,
        bbox_b: dict[str, float] | None,
    ) -> dict[str, float] | None:
        """Объединяет два bbox по странице."""
        if not bbox_a:
            return bbox_b
        if not bbox_b:
            return bbox_a
        merged = {
            "l": min(bbox_a.get("l", bbox_b["l"]), bbox_b.get("l", bbox_a["l"])),
            "t": min(bbox_a.get("t", bbox_b["t"]), bbox_b.get("t", bbox_a["t"])),
            "r": max(bbox_a.get("r", bbox_b["r"]), bbox_b.get("r", bbox_a["r"])),
            "b": max(bbox_a.get("b", bbox_b["b"]), bbox_b.get("b", bbox_a["b"])),
        }
        if bbox_a.get("coord_origin"):
            merged["coord_origin"] = bbox_a["coord_origin"]
        elif bbox_b.get("coord_origin"):
            merged["coord_origin"] = bbox_b["coord_origin"]
        return merged

    def _bbox_intersects(
        self,
        bbox_a: dict[str, float] | None,
        bbox_b: dict[str, float] | None,
    ) -> bool:
        """Проверяет пересечение прямоугольников."""
        if not bbox_a or not bbox_b:
            return False
        return not (
            bbox_a.get("r", float("-inf")) < bbox_b.get("l", float("inf"))
            or bbox_a.get("l", float("inf")) > bbox_b.get("r", float("-inf"))
            or bbox_a.get("b", float("-inf")) < bbox_b.get("t", float("inf"))
            or bbox_a.get("t", float("inf")) > bbox_b.get("b", float("-inf"))
        )
