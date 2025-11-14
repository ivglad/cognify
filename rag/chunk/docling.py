from __future__ import annotations

import itertools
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

        context_limit_raw = opts.get("context_limit") or tokenizer_opts.get("max_tokens") or 2_048
        context_limit = int(context_limit_raw)
        chunk_tokens = int(opts.get("chunk_tokens", context_limit))
        token_headroom = int(opts.get("token_headroom", 0))
        max_context_for_chunks = max(1, context_limit - token_headroom)

        docling_tokenizer: BaseTokenizer | None = None
        model_id = tokenizer_opts.get("model_id")
        if model_id:
            tokenizer_kwargs = {"trust_remote_code": True}
            hf_tokenizer = AutoTokenizer.from_pretrained(model_id, **tokenizer_kwargs)

            max_tokens_hint = tokenizer_opts.get("max_tokens")
            if max_tokens_hint is not None:
                max_tokens_for_chunker = max(
                    1,
                    min(max_context_for_chunks, chunk_tokens, int(max_tokens_hint)),
                )
            else:
                max_tokens_for_chunker = max(1, min(max_context_for_chunks, chunk_tokens))

            docling_tokenizer = HuggingFaceTokenizer(
                tokenizer=hf_tokenizer,
                max_tokens=int(max_tokens_for_chunker),
            )

        serializer_provider = self._build_serializer_provider(serializer_opts)

        chunker_kwargs: dict[str, Any] = {"merge_peers": merge_peers}
        if serializer_provider is not None:
            chunker_kwargs["serializer_provider"] = serializer_provider

        if docling_tokenizer is not None:
            chunker_kwargs["tokenizer"] = docling_tokenizer

        self._chunker = HybridChunker(**chunker_kwargs)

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

    def _make_chunk_id(self, document_id: str, chunk_index: int) -> str:
        """Формирует стабильный ID чанка без использования метаданных."""
        return f"{document_id}:{chunk_index}"

    def build_chunks(self, normalized: NormalizedDocument) -> list[Chunk]:
        """Создаёт чанки, используя Docling HybridChunker."""
        chunks: list[Chunk] = []

        for chunk_index, dl_chunk in enumerate(itertools.islice(self._iter_chunks(normalized), None)):
            contextual_text = self._chunker.contextualize(dl_chunk)
            chunk_id = self._make_chunk_id(normalized.document_id, chunk_index)
            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    document_id=normalized.document_id,
                    tenant_id=normalized.tenant_id,
                    text=contextual_text,
                    modality="text",
                    metadata={},
                )
            )

        return chunks
