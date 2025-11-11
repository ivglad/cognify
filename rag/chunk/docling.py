from __future__ import annotations

import hashlib
import itertools
import json
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from docling.chunking import HybridChunker
from docling_core.transforms.chunker.base import BaseChunk
from docling_core.transforms.chunker.hierarchical_chunker import ChunkingDocSerializer
from docling_core.transforms.chunker.hierarchical_chunker import ChunkingSerializerProvider
from docling_core.transforms.chunker.tokenizer.base import BaseTokenizer
from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
from docling_core.transforms.serializer.base import BaseDocSerializer
from docling_core.transforms.serializer.markdown import MarkdownParams
from docling_core.transforms.serializer.markdown import MarkdownPictureSerializer
from docling_core.transforms.serializer.markdown import MarkdownTableSerializer
from transformers import AutoTokenizer
from rag.utils.page_size import extract_page_size

from rag.core.interfaces import Chunker
from rag.core.types import Chunk, NormalizedDocument


class DoclingHybridChunkerPlugin(Chunker):
    """Плагин для разбиения документов на чанки с использованием Docling."""
    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        """Инициализирует чанкер с настройками токенизатора, сериализатора и таблиц."""
        opts = dict(options or {})

        tokenizer_opts = dict(opts.get("tokenizer") or {})
        serializer_opts = dict(opts.get("serializer") or {})
        merge_peers = bool(opts.get("merge_peers", True))
        context_limit = int(opts.get("context_limit") or tokenizer_opts.get("max_tokens") or 2_048)
        chunk_tokens = int(opts.get("chunk_tokens", 768))
        token_headroom = int(opts.get("token_headroom", 128))
        self._max_chunk_tokens = max(1, min(chunk_tokens, context_limit - token_headroom))

        self._hf_tokenizer = None
        docling_tokenizer: BaseTokenizer | None = None
        model_id = tokenizer_opts.get("model_id")
        if model_id:
            tokenizer_kwargs = {"trust_remote_code": True}
            docling_hf_tokenizer = AutoTokenizer.from_pretrained(model_id, **tokenizer_kwargs)
            tokenizer_max_tokens = int(
                tokenizer_opts.get("max_tokens")
                or getattr(docling_hf_tokenizer, "model_max_length", context_limit)
                or context_limit
            )
            self._hf_tokenizer = AutoTokenizer.from_pretrained(model_id, **tokenizer_kwargs)
            docling_tokenizer = HuggingFaceTokenizer(
                tokenizer=docling_hf_tokenizer,
                max_tokens=tokenizer_max_tokens,
            )

        serializer_provider = self._build_serializer_provider(serializer_opts)

        table_opts = dict(opts.get("table") or {})
        self._table_max_rows = max(1, int(table_opts.get("max_rows", 20)))
        drop_columns = table_opts.get("drop_columns") or ["№", "no"]
        self._table_drop_columns = {
            str(column).strip().lower()
            for column in drop_columns
            if str(column).strip()
        }
        self._table_trim_empty = bool(table_opts.get("trim_empty", True))

        chunker_kwargs: dict[str, Any] = {"merge_peers": merge_peers}
        if serializer_provider is not None:
            chunker_kwargs["serializer_provider"] = serializer_provider

        if docling_tokenizer is not None:
            chunker_kwargs["tokenizer"] = docling_tokenizer

        self._chunker = HybridChunker(**chunker_kwargs)

    _META_ALLOWLIST: tuple[str, ...] = (
        "chunk_index",
        "token_count",
        "doc_item_refs",
        "doc_item_labels",
        "struct_path",
        "sheet_name",
        "row_range",
        "pages",
        "page",
        "bbox",
        "bbox_norm",
        "bbox_origin",
        "original_filename",
        "original_basename",
        "title",
        "document_title",
        "label",
        "modality",
        "mimetype",
        "table_headers",
        "table_rows_total",
        "table_rows_kept",
        "table_rows_dropped",
        "table_columns_dropped",
    )

    @dataclass
    class _BBoxEntry:
        page: int | None
        bbox: list[float] | None
        origin: str | None

    @dataclass
    class _DocItemInfo:
        refs: list[str]
        labels: list[str]
        names: list[str]
        sheets: list[str]
        row_ranges: list[str]
        pages: list[int]
        bbox_entries: list["DoclingHybridChunkerPlugin._BBoxEntry"]
        table_refs: list[str]

    def _collect_doc_items_info(self, doc_items: Sequence[Any], docling_doc: Any) -> _DocItemInfo:
        """Собирает информацию о документных элементах: ссылки, метки, страницы и координаты."""
        info = self._DocItemInfo([], [], [], [], [], [], [], [])
        for item in doc_items:
            if not isinstance(item, dict):
                continue
            ref = item.get("self_ref")
            if ref:
                info.refs.append(ref)
                parent_sheet = self._resolve_sheet_name(ref, docling_doc)
                if parent_sheet:
                    info.sheets.append(parent_sheet)
            label = item.get("label")
            if isinstance(label, str):
                info.labels.append(label)
                if label.lower() == "table" and ref:
                    info.table_refs.append(ref)
            name = item.get("name") or item.get("title") or item.get("heading")
            if isinstance(name, str) and name.strip():
                info.names.append(name.strip())
            row_range = item.get("row_range")
            if isinstance(row_range, str) and row_range.strip():
                info.row_ranges.append(row_range.strip())
            prov = item.get("prov")
            if isinstance(prov, list):
                for prov_item in prov:
                    page, bbox, origin = self._extract_prov_location(prov_item)
                    if page is not None:
                        info.pages.append(page)
                    if bbox is not None:
                        info.bbox_entries.append(self._BBoxEntry(page=page, bbox=bbox, origin=origin))
        return info

    def _normalize_sheet_name(self, name: Any) -> str | None:
        """Нормализует имя листа, удаляя префиксы и пробелы."""
        if not isinstance(name, str):
            return None
        stripped = name.strip()
        if not stripped:
            return None
        if stripped.lower().startswith("sheet:"):
            stripped = stripped.split(":", 1)[1].strip()
        return stripped or None

    def _resolve_sheet_name(self, item_ref: str, docling_doc: Any) -> str | None:
        """Определяет имя листа для элемента по его ссылке."""
        if not item_ref or not hasattr(docling_doc, "resolve_ref"):
            return None
        try:
            ref_item = docling_doc.resolve_ref(item_ref)
            parent = ref_item.parent.resolve(docling_doc) if ref_item and ref_item.parent else None
            name = getattr(parent, "name", None)
            normalized = self._normalize_sheet_name(name)
            if normalized:
                return normalized
        except Exception:  # noqa: BLE001
            return None
        return None

    def _build_page_to_sheet_map(self, docling_doc: Any) -> dict[int, str]:
        """Создаёт отображение номеров страниц в имена листов."""
        mapping: dict[int, str] = {}
        if docling_doc is None:
            return mapping
        pages = getattr(docling_doc, "pages", None)
        if not pages:
            return mapping
        try:
            page_numbers = list(pages.keys())
        except Exception:  # noqa: BLE001
            try:
                page_numbers = list(range(1, len(pages) + 1))
            except Exception:  # noqa: BLE001
                page_numbers = []
        for page_no in sorted(page_numbers):
            try:
                iterator = docling_doc.iterate_items(traverse_pictures=True, page_no=page_no)
            except Exception:  # noqa: BLE001
                iterator = None
            if iterator is None:
                continue
            for item, _ in iterator:
                parent_ref = getattr(item, "parent", None)
                parent = None
                if parent_ref:
                    try:
                        parent = parent_ref.resolve(docling_doc)
                    except Exception:  # noqa: BLE001
                        parent = None
                normalized = self._normalize_sheet_name(getattr(parent, "name", None))
                if normalized:
                    mapping[page_no] = normalized
                    break
        if len(mapping) < len(page_numbers):
            groups = getattr(docling_doc, "groups", None)
            if groups:
                sheet_names: list[str] = []
                for group in groups.values():
                    normalized = self._normalize_sheet_name(getattr(group, "name", None))
                    if normalized:
                        sheet_names.append(normalized)
                if sheet_names:
                    for idx, page_no in enumerate(sorted(page_numbers)):
                        if page_no not in mapping and idx < len(sheet_names):
                            mapping[page_no] = sheet_names[idx]
        return mapping

    def _extract_prov_location(self, prov: Any) -> tuple[int | None, list[float] | None, str | None]:
        """Извлекает информацию о местоположении из провениенса."""
        if not isinstance(prov, dict):
            return None, None, None
        page = prov.get("page") or prov.get("page_no")
        page_number = page if isinstance(page, int) else None
        bbox = self._to_xyxy(prov.get("bbox")) or self._to_xyxy(prov.get("region")) or self._to_xyxy(prov)
        coord_origin = prov.get("coord_origin")
        if isinstance(coord_origin, str):
            coord_origin = coord_origin.upper()
        else:
            coord_origin = None
        return page_number, bbox, coord_origin

    def _to_xyxy(self, box: Any) -> list[float] | None:
        """Преобразует различные форматы bbox в формат [x0, y0, x1, y1]."""
        if isinstance(box, dict):
            keys_set = set(box.keys())
            if {"xmin", "ymin", "xmax", "ymax"}.issubset(keys_set):
                return [float(box[key]) for key in ("xmin", "ymin", "xmax", "ymax")]
            if {"x", "y", "w", "h"}.issubset(keys_set):
                x0 = float(box["x"])
                y0 = float(box["y"])
                x1 = x0 + float(box["w"])
                y1 = y0 + float(box["h"])
                return [x0, y0, x1, y1]
            nested_bbox = box.get("bbox")
            if isinstance(nested_bbox, (list, tuple)) and len(nested_bbox) == 4:
                return [float(value) for value in nested_bbox]
        if isinstance(box, (list, tuple)) and len(box) == 4:
            return [float(value) for value in box]
        return None

    def _merge_bboxes(self, bboxes: Sequence[list[float] | None]) -> list[float] | None:
        """Объединяет несколько bbox в один, покрывающий все."""
        valid = [bbox for bbox in bboxes if bbox]
        if not valid:
            return None
        x0, y0, x1, y1 = valid[0]
        for bbox in valid[1:]:
            x0 = min(x0, bbox[0])
            y0 = min(y0, bbox[1])
            x1 = max(x1, bbox[2])
            y1 = max(y1, bbox[3])
        return [x0, y0, x1, y1]

    def _extract_table_headers(self, chunk_text: str, table_refs: Sequence[str], docling_doc: Any) -> list[str] | None:
        """Извлекает заголовки таблицы из markdown или документа."""
        markdown_headers = self._extract_headers_from_markdown(chunk_text)
        if markdown_headers:
            return markdown_headers
        if not hasattr(docling_doc, "resolve_ref"):
            return None
        for table_ref in table_refs:
            try:
                table_item = docling_doc.resolve_ref(table_ref)
            except Exception:  # noqa: BLE001
                continue
            headers = self._headers_from_table_item(table_item)
            if headers:
                return headers
        return None

    def _extract_headers_from_markdown(self, text: str) -> list[str] | None:
        """Парсит заголовки таблицы из markdown текста."""
        if not text:
            return None
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        for idx in range(len(lines) - 1):
            if lines[idx].startswith("|") and "|" in lines[idx]:
                separator = lines[idx + 1].replace(" ", "")
                if set(separator) <= {"|", "-", ":"}:
                    header_row = lines[idx].strip("|")
                    headers = [header.strip().strip("`*") for header in header_row.split("|")]
                    if 0 < len(headers) <= 64:
                        return headers
        return None

    def _headers_from_table_item(self, table_item: Any) -> list[str] | None:
        """Извлекает заголовки из объекта таблицы Docling."""
        if table_item is None or not hasattr(table_item, "data"):
            return None
        data = getattr(table_item, "data", None)
        if data is None or not hasattr(data, "grid"):
            return None
        try:
            headers = []
            grid = data.grid
            if not grid:
                return None
            for cell in grid[0]:
                text = getattr(cell, "text", "")
                headers.append(text.strip())
            normalized_headers = [header for header in headers if header]
            return normalized_headers or None
        except Exception:  # noqa: BLE001
            return None

    def _unique_preserve_order(self, values: Sequence[Any]) -> list[Any]:
        """Удаляет дубликаты, сохраняя порядок элементов."""
        seen: set[Any] = set()
        ordered: list[Any] = []
        for value in values:
            if value not in seen:
                seen.add(value)
                ordered.append(value)
        return ordered

    def _iter_chunks(self, normalized: NormalizedDocument) -> Iterable[BaseChunk]:
        """Итерируется по чанкам, созданным Docling."""
        dl_doc = normalized.content
        if dl_doc is None:
            return []
        return self._chunker.chunk(dl_doc=dl_doc)

    def _build_serializer_provider(
        self,
        serializer_opts: Mapping[str, Any],
    ) -> ChunkingSerializerProvider | None:
        """Создаёт провайдер сериализатора для настройки вывода."""
        enabled = bool(serializer_opts.get("enabled", False)) if serializer_opts else False
        if not enabled:
            return None

        picture_params = dict(serializer_opts.get("picture", {}))
        markdown_params = dict(serializer_opts.get("markdown_params", {}))

        if picture_params:
            raise ValueError(
                "Параметры serializer.picture не поддерживаются; используйте markdown_params.image_placeholder"
            )

        markdown_params_obj = MarkdownParams(**markdown_params) if markdown_params else None

        class _Provider(ChunkingSerializerProvider):  # type: ignore[raw-type]
            def get_serializer(  # noqa: D401 - Docstring не требуется
                self,
                doc: Any,
                *,
                _markdown_params: MarkdownParams | None = markdown_params_obj,
            ) -> BaseDocSerializer:
                table_serializer = MarkdownTableSerializer()
                picture_serializer = MarkdownPictureSerializer()
                return ChunkingDocSerializer(
                    doc=doc,
                    table_serializer=table_serializer,
                    picture_serializer=picture_serializer,
                    params=_markdown_params,
                )

        return _Provider()

    def _truncate_text(self, text: str) -> tuple[str, int]:
        """Обрезает текст до лимита токенов и возвращает текст с количеством токенов."""
        if not text:
            return "", 0
        if self._hf_tokenizer is None:
            return text, len(text.split())
        tokens = self._hf_tokenizer.encode(
            text,
            add_special_tokens=False,
        )
        if len(tokens) <= self._max_chunk_tokens:
            return text, len(tokens)
        truncated_tokens = tokens[: self._max_chunk_tokens]
        truncated_text = self._hf_tokenizer.decode(truncated_tokens, skip_special_tokens=True)
        return truncated_text, len(truncated_tokens)

    def _make_chunk_id(self, document_id: str, index: int, meta: Mapping[str, Any]) -> str:
        """Генерирует уникальный ID чанка на основе его метаданных."""
        payload = {
            "document_id": document_id,
            "index": index,
            "doc_items": meta.get("doc_item_refs"),
            "modality": meta.get("modality"),
            "sheet_name": meta.get("sheet_name"),
            "row_range": meta.get("row_range"),
        }
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8"))
        return digest.hexdigest()[:32]

    def build_chunks(self, normalized: NormalizedDocument) -> list[Chunk]:
        """Основной метод создания чанков из нормализованного документа."""
        docling_doc = normalized.content
        doc_title = getattr(docling_doc, "name", None)
        chunks: list[Chunk] = []

        page_to_sheet = self._build_page_to_sheet_map(docling_doc)
        page_sizes = self._build_page_size_index(docling_doc)

        for index, chunk in enumerate(itertools.islice(self._iter_chunks(normalized), None)):
            contextual_text = self._chunker.contextualize(chunk)
            meta_raw = chunk.meta.export_json_dict() if chunk.meta is not None else {}
            meta = dict(meta_raw)

            modality_raw = str(meta_raw.get("label") or meta_raw.get("modality") or "").lower()
            table_meta_updates: dict[str, Any] = {}
            if modality_raw == "table":
                contextual_text, table_meta_updates = self._compact_markdown_tables(contextual_text)

            text, token_count = self._truncate_text(contextual_text)
            meta["token_count"] = token_count
            meta.setdefault("chunk_index", index)

            doc_info = self._DocItemInfo([], [], [], [], [], [], [], [])
            doc_items = meta.get("doc_items")
            if isinstance(doc_items, list):
                doc_info = self._collect_doc_items_info(doc_items, docling_doc)
                meta.pop("doc_items", None)

            if doc_info.refs:
                meta["doc_item_refs"] = doc_info.refs
            if doc_info.labels:
                meta["doc_item_labels"] = self._unique_preserve_order(doc_info.labels)
            if doc_info.names and "struct_path" not in meta:
                meta["struct_path"] = " > ".join(self._unique_preserve_order(doc_info.names))
            if doc_info.sheets and not meta.get("sheet_name"):
                meta["sheet_name"] = self._unique_preserve_order(doc_info.sheets)[0]
            if doc_info.row_ranges and not meta.get("row_range"):
                meta["row_range"] = self._unique_preserve_order(doc_info.row_ranges)[0]

            if doc_info.pages:
                unique_pages = sorted(set(doc_info.pages))
                meta["pages"] = unique_pages
                if len(unique_pages) == 1:
                    meta["page"] = unique_pages[0]
            if doc_info.bbox_entries:
                merged_bbox = self._merge_bboxes([entry.bbox for entry in doc_info.bbox_entries])
                if merged_bbox is not None:
                    meta["bbox"] = merged_bbox
                    normalized_bbox = self._normalize_bbox(merged_bbox, doc_info.bbox_entries, page_sizes)
                    if normalized_bbox is not None:
                        meta["bbox_norm"] = normalized_bbox

            top_level_prov = meta_raw.get("prov")
            if isinstance(top_level_prov, list):
                pages_from_meta: list[int] = []
                prov_bbox_entries: list[DoclingHybridChunkerPlugin._BBoxEntry] = []
                bboxes_from_meta: list[list[float]] = []
                for prov_item in top_level_prov:
                    page, bbox, origin = self._extract_prov_location(prov_item)
                    if page is not None:
                        pages_from_meta.append(page)
                    if bbox is not None:
                        bboxes_from_meta.append(bbox)
                        prov_bbox_entries.append(self._BBoxEntry(page=page, bbox=bbox, origin=origin))
                if pages_from_meta:
                    unique_pages = sorted(set(pages_from_meta))
                    meta.setdefault("pages", unique_pages)
                    if len(unique_pages) == 1:
                        meta.setdefault("page", unique_pages[0])
                if bboxes_from_meta and "bbox" not in meta:
                    merged_bbox = self._merge_bboxes(bboxes_from_meta)
                    if merged_bbox is not None:
                        meta["bbox"] = merged_bbox
                        normalized_bbox = self._normalize_bbox(merged_bbox, prov_bbox_entries, page_sizes)
                        if normalized_bbox is not None:
                            meta.setdefault("bbox_norm", normalized_bbox)
                meta.pop("prov", None)

            src_meta = normalized.metadata or {}
            original_filename = src_meta.get("original_filename")
            if original_filename:
                meta.setdefault("original_filename", original_filename)
            original_basename = src_meta.get("original_basename")
            if original_basename:
                meta.setdefault("original_basename", original_basename)

            title = meta.get("title") or meta.get("heading") or meta.get("name")
            if title:
                meta.setdefault("title", title)
            if doc_title:
                meta.setdefault("document_title", doc_title)
            label = meta.get("label") or meta.get("modality")
            if label:
                meta.setdefault("label", label)

            if isinstance(meta.get("origin"), dict):
                mimetype = meta["origin"].get("mimetype")
                if mimetype:
                    meta.setdefault("mimetype", mimetype)
                meta.pop("origin", None)

            if not meta.get("sheet_name"):
                sheet_from_raw = meta_raw.get("sheet_name") or meta_raw.get("sheet")
                if isinstance(sheet_from_raw, str) and sheet_from_raw.strip():
                    normalized = self._normalize_sheet_name(sheet_from_raw)
                    meta["sheet_name"] = normalized or sheet_from_raw.strip()

            if not meta.get("sheet_name"):
                page_candidate: int | None = None
                page_value = meta.get("page")
                if isinstance(page_value, int):
                    page_candidate = page_value
                else:
                    pages_list = meta.get("pages")
                    if isinstance(pages_list, list) and len(pages_list) == 1 and isinstance(pages_list[0], int):
                        page_candidate = pages_list[0]
                if page_candidate is not None:
                    sheet_name = page_to_sheet.get(page_candidate)
                    if sheet_name:
                        meta["sheet_name"] = sheet_name

            meta.pop("schema_name", None)
            meta.pop("version", None)

            headers = None
            if isinstance(meta.get("label"), str) and meta["label"].lower() == "table":
                headers = self._extract_table_headers(text, doc_info.table_refs, docling_doc)
            if headers:
                meta.setdefault("table_headers", headers)

            if table_meta_updates:
                for key, value in table_meta_updates.items():
                    meta[key] = value

            meta.pop("docling_meta", None)

            if not meta.get("title"):
                title_parts: list[str] = []
                if original_basename:
                    title_parts.append(str(original_basename))
                sheet_name = meta.get("sheet_name")
                if sheet_name:
                    title_parts.append(f"лист: {sheet_name}")
                if meta.get("page") is not None:
                    title_parts.append(f"стр.: {meta['page']}")
                if label:
                    title_parts.append(str(label))
                if title_parts:
                    meta["title"] = " | ".join(title_parts)

            modality = meta.get("modality") or meta.get("label") or modality_raw or "text"
            meta.setdefault("modality", modality)
            filtered_meta = self._filter_metadata(meta)
            chunk_id = self._make_chunk_id(normalized.document_id, index, filtered_meta)
            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    document_id=normalized.document_id,
                    tenant_id=normalized.tenant_id,
                    text=text,
                    modality=str(modality),
                    metadata=filtered_meta,
                )
            )

        return chunks

    def _filter_metadata(self, metadata: Mapping[str, Any]) -> dict[str, Any]:
        """Фильтрует метаданные, оставляя только разрешённые поля."""
        filtered: dict[str, Any] = {}
        for key in self._META_ALLOWLIST:
            if key not in metadata:
                continue
            value = metadata[key]
            if value is None:
                continue
            if isinstance(value, (list, dict)) and not value:
                continue
            filtered[key] = value
        return filtered

    def _compact_markdown_tables(self, text: str) -> tuple[str, dict[str, Any]]:
        """Уплотняет markdown таблицы, ограничивая количество строк и удаляя пустые колонки."""
        if not text.strip():
            return text, {}

        lines = text.splitlines()
        result_lines: list[str] = []
        total_rows = 0
        rows_kept = 0
        rows_dropped = 0
        dropped_columns: set[str] = set()
        i = 0
        while i < len(lines):
            line = lines[i]
            if self._is_table_header(lines, i):
                header_line = lines[i]
                separator_line = lines[i + 1]
                data_lines: list[str] = []
                j = i + 2
                while j < len(lines) and lines[j].strip().startswith("|"):
                    data_lines.append(lines[j])
                    j += 1
                processed_lines, stats = self._process_single_table(header_line, separator_line, data_lines)
                result_lines.extend(processed_lines)
                total_rows += stats["total_rows"]
                rows_kept += stats["rows_kept"]
                rows_dropped += stats["rows_dropped"]
                dropped_columns.update(stats["dropped_columns"])
                i = j
                continue
            result_lines.append(line)
            i += 1

        processed_text = "\n".join(result_lines).strip()
        meta_updates: dict[str, Any] = {}
        if total_rows:
            meta_updates["table_rows_total"] = total_rows
            meta_updates["table_rows_kept"] = rows_kept
            if rows_dropped:
                meta_updates["table_rows_dropped"] = rows_dropped
        if dropped_columns:
            meta_updates["table_columns_dropped"] = sorted(dropped_columns)
        return processed_text, meta_updates

    def _is_table_header(self, lines: Sequence[str], index: int) -> bool:
        """Проверяет, является ли строка по индексу заголовком таблицы markdown."""
        if index + 1 >= len(lines):
            return False
        header = lines[index].strip()
        separator = lines[index + 1].strip().replace(" ", "")
        if not header.startswith("|"):
            return False
        if not separator:
            return False
        return set(separator) <= {"|", "-", ":"}

    def _process_single_table(
        self,
        header_line: str,
        separator_line: str,
        data_lines: Sequence[str],
    ) -> tuple[list[str], dict[str, Any]]:
        """Обрабатывает одну таблицу, применяет ограничения и возвращает статистику."""
        header_cells = self._split_markdown_row(header_line)
        data_cells = [self._split_markdown_row(row) for row in data_lines]
        total_rows = len(data_cells)
        if not header_cells:
            lines = [header_line, separator_line, *data_lines]
            return lines, {
                "total_rows": total_rows,
                "rows_kept": min(total_rows, self._table_max_rows),
                "rows_dropped": max(0, total_rows - self._table_max_rows),
                "dropped_columns": [],
            }

        columns_to_keep = self._resolve_columns_to_keep(header_cells, data_cells)
        if not columns_to_keep:
            lines = [header_line, separator_line, *data_lines]
            return lines, {
                "total_rows": total_rows,
                "rows_kept": min(total_rows, self._table_max_rows),
                "rows_dropped": max(0, total_rows - self._table_max_rows),
                "dropped_columns": [],
            }

        trimmed_header = [header_cells[idx] if idx < len(header_cells) else "" for idx in columns_to_keep]
        trimmed_rows = [
            [row[idx] if idx < len(row) else "" for idx in columns_to_keep]
            for row in data_cells
        ]
        if self._table_trim_empty:
            trimmed_rows = [row for row in trimmed_rows if any(cell.strip() for cell in row)]

        total_rows_adjusted = len(trimmed_rows)
        rows_kept = min(total_rows_adjusted, self._table_max_rows)
        rows_dropped = max(0, total_rows_adjusted - rows_kept)
        visible_rows = trimmed_rows[:rows_kept]

        formatted_lines = [
            self._format_markdown_row(trimmed_header),
            self._format_markdown_separator(len(trimmed_header)),
        ]
        formatted_lines.extend(self._format_markdown_row(row) for row in visible_rows)
        if rows_dropped:
            formatted_lines.append(f"_Скрыто строк: {rows_dropped}_")

        dropped_columns = [
            header_cells[idx].strip()
            for idx in range(len(header_cells))
            if idx not in columns_to_keep and header_cells[idx].strip()
        ]

        stats = {
            "total_rows": total_rows_adjusted,
            "rows_kept": rows_kept,
            "rows_dropped": rows_dropped,
            "dropped_columns": dropped_columns,
        }
        return formatted_lines, stats

    def _split_markdown_row(self, line: str) -> list[str]:
        """Разделяет строку markdown таблицы на ячейки."""
        row = line.strip().strip("|")
        return [cell.strip() for cell in row.split("|")]

    def _format_markdown_row(self, cells: Sequence[str]) -> str:
        """Форматирует ячейки в строку markdown таблицы."""
        normalized_cells = [cell if cell else "" for cell in cells]
        return "| " + " | ".join(normalized_cells) + " |"

    def _format_markdown_separator(self, columns: int) -> str:
        """Создаёт строку-разделитель для markdown таблицы."""
        return "| " + " | ".join("---" for _ in range(columns)) + " |"

    def _resolve_columns_to_keep(
        self,
        header_cells: Sequence[str],
        data_cells: Sequence[Sequence[str]],
    ) -> list[int]:
        """Определяет какие колонки таблицы следует сохранить."""
        columns_to_keep: list[int] = []
        for idx, header in enumerate(header_cells):
            normalized = header.strip().lower()
            if normalized in self._table_drop_columns:
                continue
            columns_to_keep.append(idx)

        if self._table_trim_empty and data_cells:
            non_empty_columns: list[int] = []
            for idx in columns_to_keep:
                if any((row[idx].strip() if idx < len(row) else "") for row in data_cells):
                    non_empty_columns.append(idx)
            columns_to_keep = non_empty_columns

        return columns_to_keep

    def _normalize_bbox(
        self,
        bbox: list[float],
        entries: Sequence["DoclingHybridChunkerPlugin._BBoxEntry"],
        page_sizes: Mapping[int, tuple[float, float]],
    ) -> list[float] | None:
        """Нормализует bbox в относительные координаты страницы."""
        page_candidate: int | None = None
        origin_candidate: str | None = None
        for entry in entries:
            if entry is None or entry.bbox is None or entry.page is None:
                continue
            if page_candidate is None:
                page_candidate = entry.page
                origin_candidate = entry.origin
            elif entry.page != page_candidate:
                return None
            if origin_candidate is None and entry.origin:
                origin_candidate = entry.origin
        if page_candidate is None:
            return None
        dimensions = page_sizes.get(page_candidate)
        if not dimensions:
            return None
        width, height = dimensions
        if width <= 0 or height <= 0:
            return None

        x0, y0, x1, y1 = bbox
        if origin_candidate == "BOTTOMLEFT":
            y0, y1 = height - y1, height - y0

        normalized = [
            max(0.0, min(1.0, value))
            for value in (x0 / width, y0 / height, x1 / width, y1 / height)
        ]
        if normalized[2] <= normalized[0] or normalized[3] <= normalized[1]:
            return None
        return normalized

    def _build_page_size_index(self, docling_doc: Any) -> dict[int, tuple[float, float]]:
        """Строит индекс размеров страниц для нормализации bbox."""
        sizes: dict[int, tuple[float, float]] = {}
        if docling_doc is None:
            return sizes
        pages = getattr(docling_doc, "pages", None)
        if isinstance(pages, dict):
            iterator = pages.items()
        elif isinstance(pages, (list, tuple)):
            iterator = enumerate(pages, start=1)
        else:
            return sizes
        for key, page in iterator:
            page_no = self._resolve_page_number(page, key)
            if page_no is None:
                continue
            size = getattr(page, "size", None)
            dimensions = extract_page_size(size)
            if dimensions:
                sizes[page_no] = dimensions
        return sizes

    def _resolve_page_number(self, page: Any, fallback: Any) -> int | None:
        """Определяет номер страницы из объекта или запасного значения."""
        page_no = getattr(page, "page_no", None)
        if isinstance(page_no, int):
            return page_no
        if isinstance(fallback, int):
            return fallback
        try:
            return int(fallback)
        except (TypeError, ValueError):
            return None
