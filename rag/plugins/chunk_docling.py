from __future__ import annotations

import hashlib
import itertools
import json
from typing import Any, Iterable, Mapping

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
        chunks: list[Chunk] = []
        for index, chunk in enumerate(itertools.islice(self._iter_chunks(normalized), None)):
            contextual_text = self._chunker.contextualize(chunk)
            meta = chunk.meta.export_json_dict() if chunk.meta is not None else {}
            modality = (meta.get("modality") or meta.get("label") or "text").lower()
            # Обычный случай (без кастомного разрезания таблиц)
            text, token_count = self._truncate_text(contextual_text)
            doc_items = meta.get("doc_items")
            if isinstance(doc_items, list):
                refs = []
                for item in doc_items:
                    if isinstance(item, dict):
                        ref = item.get("self_ref")
                        if ref:
                            refs.append(ref)
                        sheet = item.get("sheet_name")
                        if sheet and "sheet_name" not in meta:
                            meta["sheet_name"] = sheet
                        row_range = item.get("row_range")
                        if row_range and "row_range" not in meta:
                            meta["row_range"] = row_range
                if refs:
                    meta["doc_item_refs"] = refs
            meta["token_count"] = token_count
            meta["contextualized"] = True
            meta.setdefault("chunk_index", index)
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
