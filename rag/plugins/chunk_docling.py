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

from rag.workers.common import Chunk, Chunker, NormalizedDocument


class DoclingHybridChunkerPlugin(Chunker):
    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        opts = dict(options or {})

        tokenizer_opts = dict(opts.get("tokenizer") or {})
        serializer_opts = dict(opts.get("serializer") or {})
        merge_peers = bool(opts.get("merge_peers", True))
        context_limit = int(opts.get("context_limit", 2_048))
        chunk_tokens = int(opts.get("chunk_tokens", 768))
        token_headroom = int(opts.get("token_headroom", 128))
        self._max_chunk_tokens = max(1, min(chunk_tokens, context_limit - token_headroom))

        self._hf_tokenizer = None
        docling_tokenizer: BaseTokenizer | None = None
        model_id = tokenizer_opts.get("model_id")
        if model_id:
            hf_tokenizer = AutoTokenizer.from_pretrained(model_id)
            tokenizer_max_tokens = int(
                tokenizer_opts.get("max_tokens")
                or getattr(hf_tokenizer, "model_max_length", context_limit)
                or context_limit
            )
            self._hf_tokenizer = hf_tokenizer
            docling_tokenizer = HuggingFaceTokenizer(
                tokenizer=hf_tokenizer,
                max_tokens=tokenizer_max_tokens,
            )

        serializer_provider = self._build_serializer_provider(serializer_opts)

        chunker_kwargs: dict[str, Any] = {"merge_peers": merge_peers}
        if serializer_provider is not None:
            chunker_kwargs["serializer_provider"] = serializer_provider

        if docling_tokenizer is not None:
            chunker_kwargs["tokenizer"] = docling_tokenizer

        self._chunker = HybridChunker(**chunker_kwargs)

    @dataclass
    class _DocItemInfo:
        refs: list[str]
        labels: list[str]
        names: list[str]
        sheets: list[str]
        row_ranges: list[str]
        pages: list[int]
        bboxes: list[list[float]]
        table_refs: list[str]

    def _collect_doc_items_info(self, doc_items: Sequence[Any], docling_doc: Any) -> _DocItemInfo:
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
                    page, bbox = self._extract_prov_location(prov_item)
                    if page is not None:
                        info.pages.append(page)
                    if bbox is not None:
                        info.bboxes.append(bbox)
        return info

    def _resolve_sheet_name(self, item_ref: str, docling_doc: Any) -> str | None:
        if not item_ref or not hasattr(docling_doc, "resolve_ref"):
            return None
        try:
            ref_item = docling_doc.resolve_ref(item_ref)
            parent = ref_item.parent.resolve(docling_doc) if ref_item and ref_item.parent else None
            name = getattr(parent, "name", None)
            if isinstance(name, str) and name.strip():
                return name.strip()
        except Exception:  # noqa: BLE001
            return None
        return None

    def _extract_prov_location(self, prov: Any) -> tuple[int | None, list[float] | None]:
        if not isinstance(prov, dict):
            return None, None
        page = prov.get("page") or prov.get("page_no")
        page_number = page if isinstance(page, int) else None
        bbox = self._to_xyxy(prov.get("bbox")) or self._to_xyxy(prov.get("region")) or self._to_xyxy(prov)
        return page_number, bbox

    def _to_xyxy(self, box: Any) -> list[float] | None:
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

    def _merge_bboxes(self, bboxes: Sequence[list[float]]) -> list[float] | None:
        if not bboxes:
            return None
        x0, y0, x1, y1 = bboxes[0]
        for bbox in bboxes[1:]:
            x0 = min(x0, bbox[0])
            y0 = min(y0, bbox[1])
            x1 = max(x1, bbox[2])
            y1 = max(y1, bbox[3])
        return [x0, y0, x1, y1]

    def _extract_table_headers(self, chunk_text: str, table_refs: Sequence[str], docling_doc: Any) -> list[str] | None:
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
        seen: set[Any] = set()
        ordered: list[Any] = []
        for value in values:
            if value not in seen:
                seen.add(value)
                ordered.append(value)
        return ordered

    def _iter_chunks(self, normalized: NormalizedDocument) -> Iterable[BaseChunk]:
        dl_doc = normalized.content
        if dl_doc is None:
            return []
        return self._chunker.chunk(dl_doc=dl_doc)

    def _build_serializer_provider(
        self,
        serializer_opts: Mapping[str, Any],
    ) -> ChunkingSerializerProvider | None:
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
        if not text:
            return "", 0
        if self._hf_tokenizer is None:
            return text, len(text.split())
        tokens = self._hf_tokenizer.encode(
            text,
            add_special_tokens=False,
            truncation=True,
            max_length=self._max_chunk_tokens,
        )
        if len(tokens) <= self._max_chunk_tokens:
            return text, len(tokens)
        truncated_tokens = tokens[: self._max_chunk_tokens]
        truncated_text = self._hf_tokenizer.decode(truncated_tokens, skip_special_tokens=True)
        return truncated_text, len(truncated_tokens)

    

    def _make_chunk_id(self, document_id: str, index: int, meta: Mapping[str, Any]) -> str:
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
        docling_doc = normalized.content
        doc_title = getattr(docling_doc, "name", None)
        chunks: list[Chunk] = []

        for index, chunk in enumerate(itertools.islice(self._iter_chunks(normalized), None)):
            contextual_text = self._chunker.contextualize(chunk)
            meta_raw = chunk.meta.export_json_dict() if chunk.meta is not None else {}
            meta = dict(meta_raw)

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
            if doc_info.bboxes:
                merged_bbox = self._merge_bboxes(doc_info.bboxes)
                if merged_bbox is not None:
                    meta["bbox"] = merged_bbox

            top_level_prov = meta_raw.get("prov")
            if isinstance(top_level_prov, list):
                pages_from_meta: list[int] = []
                bboxes_from_meta: list[list[float]] = []
                for prov_item in top_level_prov:
                    page, bbox = self._extract_prov_location(prov_item)
                    if page is not None:
                        pages_from_meta.append(page)
                    if bbox is not None:
                        bboxes_from_meta.append(bbox)
                if pages_from_meta:
                    unique_pages = sorted(set(pages_from_meta))
                    meta.setdefault("pages", unique_pages)
                    if len(unique_pages) == 1:
                        meta.setdefault("page", unique_pages[0])
                if bboxes_from_meta and "bbox" not in meta:
                    merged_bbox = self._merge_bboxes(bboxes_from_meta)
                    if merged_bbox is not None:
                        meta["bbox"] = merged_bbox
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
                    meta["sheet_name"] = sheet_from_raw.strip()

            meta.pop("schema_name", None)
            meta.pop("version", None)

            headers = None
            if isinstance(meta.get("label"), str) and meta["label"].lower() == "table":
                headers = self._extract_table_headers(text, doc_info.table_refs, docling_doc)
            if headers:
                meta.setdefault("table_headers", headers)

            # meta["docling_meta"] = meta_raw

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

            modality = meta.get("modality") or meta.get("label") or "text"
            chunk_id = self._make_chunk_id(normalized.document_id, index, meta)
            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    document_id=normalized.document_id,
                    tenant_id=normalized.tenant_id,
                    text=text,
                    modality=str(modality),
                    metadata=meta,
                )
            )

        return chunks
