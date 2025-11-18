from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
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

    def __init__(self) -> None:
        """Инициализирует вспомогательные структуры (например, зоны таблиц)."""
        self._zone_manager = _TableZoneManager()

    def build(self, normalized: NormalizedDocument, dl_chunk: BaseChunk) -> dict[str, Any]:
        """Собирает метаданные для одного чанка."""
        doc = normalized.content
        meta: Any | None = getattr(dl_chunk, "meta", None)
        doc_items: list[DocItem] = list(getattr(meta, "doc_items", []) or [])
        if not doc_items:
            return {}

        table_items = self._find_table_items(doc, doc_items)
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

        headings, section_info, page_name = self._collect_structure_details(meta, doc, doc_items)
        if headings:
            chunk_meta["headings"] = headings
        if section_info:
            chunk_meta["section"] = section_info
        if page_name:
            chunk_meta["page_name"] = page_name

        if table_items:
            tables_info: list[dict[str, Any]] = []
            for table_item in table_items:
                table_info = self._collect_table_info(doc, table_item, bbox_by_page)
                if table_info:
                    tables_info.append(table_info)
            if tables_info:
                chunk_meta["tables"] = tables_info

        items_summary = self._summarize_items(doc_items)
        if items_summary:
            chunk_meta["items"] = items_summary

        return chunk_meta

    def apply_table_zone(
        self,
        document_id: str,
        metadata: dict[str, Any],
        chunk_text: str,
    ) -> tuple[dict[str, Any], str | None]:
        """Обогащает все таблицы чанка зонами и возвращает заголовок для префикса."""
        tables = metadata.get("tables")
        if not isinstance(tables, list) or not tables:
            return metadata, None

        logical_title_for_prefix: str | None = None

        table_entries: list[tuple[float, dict[str, Any], int, dict[str, float], str | None]] = []

        for table_block in tables:
            if not isinstance(table_block, dict):
                continue

            page_primary: int | None = None
            page_numbers = table_block.get("page_numbers")
            if isinstance(page_numbers, list) and page_numbers:
                try:
                    page_primary = int(page_numbers[0])
                except (TypeError, ValueError):  # noqa: BLE001
                    page_primary = None
            if page_primary is None:
                raw_page = metadata.get("page_primary")
                try:
                    page_primary = int(raw_page) if raw_page is not None else None
                except (TypeError, ValueError):  # noqa: BLE001
                    page_primary = None
            if page_primary is None:
                continue

            bbox = self._extract_primary_bbox(metadata, table_block)
            if bbox is None:
                continue

            title_candidate = self._select_logical_title_candidate(table_block)
            top = float(bbox.get("t", float("inf")))
            table_entries.append((top, table_block, page_primary, bbox, title_candidate))

        for _, table_block, page_primary, bbox, title_candidate in sorted(table_entries, key=lambda entry: entry[0]):
            zone = self._zone_manager.assign_zone(
                document_id=document_id,
                page=page_primary,
                bbox=bbox,
                title_candidate=title_candidate,
            )
            if zone is None:
                continue

            table_block["zone_id"] = zone.zone_id
            logical_title = zone.logical_title
            if logical_title:
                table_block["logical_title"] = logical_title
                if (
                    logical_title_for_prefix is None
                    and self._should_prefix_logical_title(chunk_text, logical_title)
                ):
                    logical_title_for_prefix = logical_title

        return metadata, logical_title_for_prefix

    def _extract_primary_bbox(
        self,
        metadata: dict[str, Any],
        table_block: dict[str, Any] | None,
    ) -> dict[str, float] | None:
        """Возвращает bbox основной страницы таблицы, а при его отсутствии – чанка.

        В качестве основы берём page_numbers конкретной таблицы, а затем при необходимости
        используем page_primary всего чанка.
        """
        page_primary: int | None = None
        if isinstance(table_block, dict):
            page_numbers = table_block.get("page_numbers")
            if isinstance(page_numbers, list) and page_numbers:
                try:
                    page_primary = int(page_numbers[0])
                except (TypeError, ValueError):  # noqa: BLE001
                    page_primary = None
        if page_primary is None:
            raw_page = metadata.get("page_primary")
            try:
                page_primary = int(raw_page) if raw_page is not None else None
            except (TypeError, ValueError):  # noqa: BLE001
                page_primary = None
        if page_primary is None:
            return None
        table_bboxes = None
        if isinstance(table_block, dict):
            table_bboxes = table_block.get("bboxes")
        if isinstance(table_bboxes, list):
            for entry in table_bboxes:
                if (
                    isinstance(entry, dict)
                    and entry.get("page") == page_primary
                    and isinstance(entry.get("bbox"), dict)
                ):
                    return dict(entry["bbox"])
            if table_bboxes:
                fallback = table_bboxes[0]
                if isinstance(fallback, dict) and isinstance(fallback.get("bbox"), dict):
                    return dict(fallback["bbox"])
        bboxes = metadata.get("chunk_bboxes")
        if not isinstance(bboxes, list):
            return None
        for entry in bboxes:
            if not isinstance(entry, dict):
                continue
            if entry.get("page") == page_primary:
                bbox = entry.get("bbox")
                if isinstance(bbox, dict):
                    return dict(bbox)
        if bboxes:
            fallback = bboxes[0]
            if isinstance(fallback, dict):
                bbox = fallback.get("bbox")
                if isinstance(bbox, dict):
                    return dict(bbox)
        return None

    def _select_logical_title_candidate(self, table_block: dict[str, Any]) -> str | None:
        """Выбирает логический заголовок таблицы из структурных данных.

        Приоритет: структурный кандидат (анализ TableData) → caption.
        Если ничего не найдено, возвращает None, не пытаясь угадывать по тексту чанка.
        """
        preferred_keys = ["title_candidate", "caption"]
        for key in preferred_keys:
            raw_value = table_block.get(key)
            if isinstance(raw_value, str):
                value = raw_value.strip()
                if value:
                    return value

        return None

    def _should_prefix_logical_title(self, chunk_text: str, title: str) -> bool:
        """Проверяет, нужно ли добавлять логический заголовок в текст чанка."""
        normalized_title = title.strip()
        if not normalized_title:
            return False
        head_fragment = "\n".join(chunk_text.splitlines()[:6]).casefold()
        return normalized_title.casefold() not in head_fragment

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
    ) -> tuple[list[str] | None, dict[str, Any] | None, str | None]:
        """Определяет заголовки, секцию и название листа."""
        headings = list(getattr(meta, "headings", None) or [])
        section = self._find_section_heading(doc, doc_items)
        if headings and section is None:
            section = {"title": headings[-1], "path": headings}
        page_name = self._find_page_name(doc, doc_items)
        return (headings or None, section, page_name)

    def _collect_table_info(
        self,
        doc: Any,
        table_item: TableItem,
        bbox_by_page: dict[int, dict[str, float]] | None,
    ) -> dict[str, Any] | None:
        """Формирует блок с информацией по таблице из Docling."""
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

            page_name = self._find_page_name(doc, [table_item])
            if page_name:
                table_info["page_name"] = page_name

        header_rows = self._extract_table_header_rows(table_item)
        if header_rows:
            table_info["header_rows"] = header_rows

        row_range = self._estimate_table_row_range(table_item, bbox_by_page)
        if row_range:
            table_info["row_range"] = row_range

        table_bboxes = self._format_table_bboxes(table_item)
        if table_bboxes:
            table_info["bboxes"] = table_bboxes

        structure = self._analyze_table_structure(table_item)
        if structure:
            title_candidate = structure.get("logical_title_candidate")
            if title_candidate and not table_info.get("title_candidate"):
                table_info["title_candidate"] = title_candidate

        return table_info

    def _format_table_bboxes(self, table_item: TableItem) -> list[dict[str, Any]] | None:
        """Возвращает список bbox таблицы по страницам."""
        prov_list = getattr(table_item, "prov", None) or []
        entries: list[dict[str, Any]] = []
        for prov in prov_list:
            page_no = getattr(prov, "page_no", None)
            bbox = self._normalize_bbox(getattr(prov, "bbox", None))
            if page_no is None or not bbox:
                continue
            entries.append({"page": int(page_no), "bbox": bbox})
        return entries or None

    def _analyze_table_structure(self, table_item: TableItem) -> dict[str, Any] | None:
        """Извлекает структурные признаки таблицы (размеры, возможный заголовок)."""
        data = getattr(table_item, "data", None)
        if data is None:
            return None

        structure: dict[str, Any] = {}
        num_rows = getattr(data, "num_rows", None)
        num_cols = getattr(data, "num_cols", None)
        grid = getattr(data, "grid", None)
        if num_rows is None and isinstance(grid, list):
            num_rows = len(grid)
        if num_cols is None and isinstance(grid, list):
            num_cols = max((len(row or []) for row in grid if row), default=0) or None

        logical_title = self._select_structural_title_from_grid(grid, num_cols)
        if logical_title:
            structure["logical_title_candidate"] = logical_title

        return structure or None

    def _select_structural_title_from_grid(
        self,
        grid: Any,
        num_cols: int | None,
    ) -> str | None:
        """Ищет заголовок в структуре таблицы, рассматривая верхние строки и span."""
        if not grid:
            return None
        effective_cols = num_cols if isinstance(num_cols, int) and num_cols > 0 else None
        if effective_cols is None:
            effective_cols = 0
            for row in grid:
                if row:
                    effective_cols = max(effective_cols, len(row))
            if effective_cols == 0:
                effective_cols = 1

        max_span_threshold = max(2, int(effective_cols * 0.6))
        # Используем только верхнюю часть таблицы (первые две строки) как
        # источник структурного заголовка.
        for row_idx, row in enumerate(grid[:2]):
            cells = list(row or [])
            if not cells:
                continue
            # Если вся строка состоит из одного содержательного элемента — считаем это заголовком.
            if len(cells) == 1:
                text = (getattr(cells[0], "text", "") or "").strip()
                if text:
                    return text
            for cell in cells:
                text = (getattr(cell, "text", "") or "").strip()
                if not text:
                    continue
                col_span = getattr(cell, "col_span", None)
                if col_span is None:
                    col_span = getattr(cell, "colspan", None)
                try:
                    span = int(col_span) if col_span is not None else 1
                except (TypeError, ValueError):
                    span = 1
                if span >= max_span_threshold:
                    return text
                if effective_cols == 1:
                    return text
        return None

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

    def _find_table_items(self, doc: Any, doc_items: list[DocItem]) -> list[TableItem]:
        """Возвращает все таблицы, связанные с чанкoм (прямые и по ссылкам)."""
        tables: list[TableItem] = []

        for item in doc_items:
            if isinstance(item, TableItem):
                if item not in tables:
                    tables.append(item)

        for item in doc_items:
            label = getattr(item, "label", None)
            label_value = getattr(label, "value", label)
            if str(label_value) != "table":
                continue
            if isinstance(item, TableItem):
                table = item
            else:
                ref = getattr(item, "self_ref", None)
                table = self._resolve_table_by_ref(doc, ref)
            if isinstance(table, TableItem) and table not in tables:
                tables.append(table)

        return tables

    def _resolve_table_by_ref(self, doc: Any, ref: Any) -> TableItem | None:
        """Разрешает ссылку вида "#/tables/49" до реального TableItem."""
        if doc is None or not isinstance(ref, str):
            return None
        if not ref.startswith("#/"):
            return None

        path_parts = [part for part in ref[2:].split("/") if part]
        current: Any = doc
        for part in path_parts:
            try:
                if part.isdigit():
                    index = int(part)
                    current = current[index]
                else:
                    current = getattr(current, part)
            except Exception:  # noqa: BLE001
                return None
            if current is None:
                return None

        return current if isinstance(current, TableItem) else None

    def _find_page_name(self, doc: Any, doc_items: list[DocItem]) -> str | None:
        """Возвращает имя листа/слайда (если Docling его сохранил)."""
        if doc is None:
            return None
        for item in doc_items:
            for ancestor in self._iter_item_ancestors(doc, item):
                if not isinstance(ancestor, GroupItem):
                    continue

                raw_name = getattr(ancestor, "name", None)
                name = raw_name.strip() if isinstance(raw_name, str) else None

                # Явный случай: лист/слайд помечен специальной меткой.
                if ancestor.label in {GroupLabel.SHEET, GroupLabel.SLIDE}:
                    return name or "Лист"

                # Обобщённый случай для таблиц из электронных листов: Docling
                # может кодировать имя листа в поле name вида "sheet: <имя>" даже
                # при метке section. В этом случае используем поле name как
                # название листа.
                if isinstance(name, str) and name.casefold().startswith("sheet:"):
                    suffix = name.split(":", 1)[-1].strip()
                    return suffix or name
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
        # Рассматриваем только верхнюю часть таблицы: первые две строки.
        for row_idx, row in enumerate(grid[:2]):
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

        def _coord(source: dict[str, float], key: str) -> float | None:
            value = source.get(key)
            if value is None:
                return None
            try:
                return float(value)
            except (TypeError, ValueError):
                return None

        def _min_coord(key: str) -> float | None:
            values = [val for val in (_coord(bbox_a, key), _coord(bbox_b, key)) if val is not None]
            return min(values) if values else None

        def _max_coord(key: str) -> float | None:
            values = [val for val in (_coord(bbox_a, key), _coord(bbox_b, key)) if val is not None]
            return max(values) if values else None

        merged: dict[str, float] = {}
        coord_l = _min_coord("l")
        coord_t = _min_coord("t")
        coord_r = _max_coord("r")
        coord_b = _max_coord("b")
        if coord_l is not None:
            merged["l"] = coord_l
        if coord_t is not None:
            merged["t"] = coord_t
        if coord_r is not None:
            merged["r"] = coord_r
        if coord_b is not None:
            merged["b"] = coord_b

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


@dataclass
class _TableZone:
    """Описывает табличную зону на странице."""

    zone_id: str
    page: int
    bbox: dict[str, float]
    logical_title: str | None = None


@dataclass
class _TableZoneState:
    """Хранит зоны для одного документа."""

    zones_by_page: dict[int, list[_TableZone]] = field(default_factory=lambda: defaultdict(list))
    counter: int = 0


class _TableZoneManager:
    """Отвечает за группировку чанков таблиц по зонам."""

    def __init__(self) -> None:
        self._states: dict[str, _TableZoneState] = {}

    def assign_zone(
        self,
        document_id: str,
        page: int,
        bbox: dict[str, float],
        title_candidate: str | None,
    ) -> _TableZone | None:
        """Находит или создаёт зону для переданного чанка."""
        state = self._states.setdefault(document_id, _TableZoneState())
        page_zones = state.zones_by_page[page]
        zone = self._find_matching_zone(page_zones, bbox)
        if zone is None:
            state.counter += 1
            zone_id = f"{document_id}:page{page}:zone{state.counter}"
            zone = _TableZone(zone_id=zone_id, page=page, bbox=dict(bbox))
            page_zones.append(zone)
        else:
            zone.bbox = self._merge_bbox(zone.bbox, bbox)

        if title_candidate and not zone.logical_title:
            zone.logical_title = title_candidate
        return zone

    def _find_matching_zone(
        self,
        zones: list[_TableZone],
        bbox: dict[str, float],
    ) -> _TableZone | None:
        """Возвращает зону с пересекающимся bbox."""
        for zone in zones:
            if self._is_same_zone(zone.bbox, bbox):
                return zone
        return None

    def _is_same_zone(
        self,
        bbox_a: dict[str, float],
        bbox_b: dict[str, float],
    ) -> bool:
        """Проверяет, относятся ли два bbox к одной зоне (простое пересечение)."""
        if not bbox_a or not bbox_b:
            return False

        overlap_left = max(bbox_a.get("l", 0.0), bbox_b.get("l", 0.0))
        overlap_right = min(bbox_a.get("r", 0.0), bbox_b.get("r", 0.0))
        overlap_top = max(bbox_a.get("t", 0.0), bbox_b.get("t", 0.0))
        overlap_bottom = min(bbox_a.get("b", 0.0), bbox_b.get("b", 0.0))

        return overlap_right > overlap_left and overlap_bottom > overlap_top

    def _merge_bbox(
        self,
        bbox_a: dict[str, float],
        bbox_b: dict[str, float],
    ) -> dict[str, float]:
        """Объединяет два bbox так, чтобы зона покрывала оба чанка."""
        merged = {
            "l": min(bbox_a.get("l", bbox_b.get("l", 0.0)), bbox_b.get("l", bbox_a.get("l", 0.0))),
            "t": min(bbox_a.get("t", bbox_b.get("t", 0.0)), bbox_b.get("t", bbox_a.get("t", 0.0))),
            "r": max(bbox_a.get("r", bbox_b.get("r", 0.0)), bbox_b.get("r", bbox_a.get("r", 0.0))),
            "b": max(bbox_a.get("b", bbox_b.get("b", 0.0)), bbox_b.get("b", bbox_a.get("b", 0.0))),
        }
        return merged
