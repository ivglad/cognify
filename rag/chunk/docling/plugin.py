from __future__ import annotations

import itertools
import json
import logging
import re
from pathlib import Path
from typing import Any, Iterable, Mapping

from docling.chunking import HybridChunker
from docling_core.transforms.chunker.base import BaseChunk
from docling_core.transforms.chunker.hierarchical_chunker import (
    ChunkingDocSerializer,
    ChunkingSerializerProvider,
)
from docling_core.transforms.chunker.tokenizer.base import BaseTokenizer
from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
from docling_core.transforms.serializer.base import BaseDocSerializer
from docling_core.transforms.serializer.markdown import (
    MarkdownParams,
    MarkdownPictureSerializer,
    MarkdownTableSerializer,
)
from docling_core.transforms.chunker.hierarchical_chunker import TripletTableSerializer
from transformers import AutoTokenizer

from rag.core.interfaces import Chunker
from rag.core.types import Chunk, NormalizedDocument

from .metadata import ChunkMetadataBuilder

logger = logging.getLogger(__name__)
_DOC_SNAPSHOT_DIR = Path(__file__).resolve().parents[3] / "tmp"
_DOC_JSON_SNAPSHOT_PATH = _DOC_SNAPSHOT_DIR / "docling_document.json"
_DOC_MD_SNAPSHOT_PATH = _DOC_SNAPSHOT_DIR / "docling_document.md"
_NONE_CELL_PATTERN = re.compile(r"(\|[ \t]*)None([ \t]*\|)")


class DoclingHybridChunkerPlugin(Chunker):
    """Плагин для разбиения документов на чанки с использованием Docling."""

    def __init__(self, options: Mapping[str, Any] | None = None) -> None:
        """Инициализирует чанкер с настройками токенизатора, сериализатора и таблиц."""
        opts = dict(options or {})

        tokenizer_opts = dict(opts.get("tokenizer") or {})
        serializer_opts = dict(opts.get("serializer") or {})
        merge_peers = bool(opts.get("merge_peers", True))

        context_limit_raw = (
            opts.get("context_limit")
            or tokenizer_opts.get("max_tokens")
            or 2_048
        )
        context_limit = int(context_limit_raw)
        self.chunk_tokens = int(opts.get("chunk_tokens", context_limit))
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
                    min(max_context_for_chunks, self.chunk_tokens, int(max_tokens_hint)),
                )
            else:
                max_tokens_for_chunker = max(1, min(max_context_for_chunks, self.chunk_tokens))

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
        self._metadata_builder = ChunkMetadataBuilder()

    def _iter_chunks(self, normalized: NormalizedDocument) -> Iterable[BaseChunk]:
        """Итерируется по чанкам, созданным Docling."""
        dl_doc = normalized.content
        if dl_doc is None:
            return []
        try:
            self._export_doc_formats(dl_doc)
            if hasattr(dl_doc, "model_dump"):
                doc_repr = dl_doc.model_dump()
            elif hasattr(dl_doc, "export_json_dict"):
                doc_repr = dl_doc.export_json_dict()
            else:
                doc_repr = repr(dl_doc)
            # logger.warning("DoclingDocument перед чанкингом: %s", doc_repr)
            self._store_doc_snapshot(doc_repr)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Не удалось сериализовать DoclingDocument перед чанкингом: %r",
                exc,
            )
        return self._chunker.chunk(dl_doc=dl_doc)

    def _store_doc_snapshot(self, doc_repr: Any) -> None:
        """Сохраняет срез DoclingDocument в tmp/docling_document.json."""
        try:
            serialized = json.dumps(doc_repr, ensure_ascii=False, indent=2, default=str)
            self._write_snapshot_file(_DOC_JSON_SNAPSHOT_PATH, serialized)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Не удалось записать DoclingDocument в %s: %r",
                _DOC_JSON_SNAPSHOT_PATH,
                exc,
            )

    def _export_doc_formats(self, dl_doc: Any) -> None:
        """Экспортирует DoclingDocument в Markdown и HTML перед чанкингом."""
        export_targets = (
            ("export_to_markdown", _DOC_MD_SNAPSHOT_PATH),
        )
        for method_name, target_path in export_targets:
            exporter = getattr(dl_doc, method_name, None)
            if not callable(exporter):
                continue
            try:
                exported = exporter()
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Не удалось экспортировать DoclingDocument через %s: %r",
                    method_name,
                    exc,
                )
                continue
            if exported is None:
                continue
            self._write_snapshot_file(target_path, str(exported))

    def _write_snapshot_file(self, path: Path, content: str) -> None:
        """Обеспечивает каталог и записывает снапшот в файл."""
        _DOC_SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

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
        use_triplet = bool(serializer_opts.get("triplet_tables", False))

        if picture_params:
            raise ValueError(
                "Параметры serializer.picture не поддерживаются; используйте markdown_params.image_placeholder",
            )

        markdown_params_obj = (
            MarkdownParams(**markdown_params)
            if markdown_params
            else None
        )

        class _Provider(ChunkingSerializerProvider):  # type: ignore[raw-type]
            def get_serializer(  # noqa: D401
                self,
                doc: Any,
                *,
                _markdown_params: MarkdownParams | None = markdown_params_obj,
            ) -> BaseDocSerializer:
                # Выбираем представление таблиц: Markdown либо Triplet, в зависимости от настроек.
                table_serializer = (
                    TripletTableSerializer()
                    if use_triplet
                    else MarkdownTableSerializer()
                )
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
        """Создаёт чанки, используя Docling HybridChunker и кастомный мерж."""
        chunks: list[Chunk] = []

        # Получаем итератор базовых чанков от Docling (без мержа, так как merge_peers=False в конфиге)
        raw_chunks = self._iter_chunks(normalized)
        
        # Запускаем наш кастомный мерж
        merged_chunks_iter = self._merge_chunks(
            raw_chunks, 
            normalized, 
            max_tokens=self.chunk_tokens
        )

        for chunk_index, chunk in enumerate(merged_chunks_iter):
            # Присваиваем стабильный ID
            chunk_id = self._make_chunk_id(normalized.document_id, chunk_index)
            
            # Создаем новый объект Chunk с корректным ID
            final_chunk = Chunk(
                chunk_id=chunk_id,
                document_id=chunk.document_id,
                tenant_id=chunk.tenant_id,
                text=chunk.text,
                modality=chunk.modality,
                metadata=chunk.metadata,
            )
            chunks.append(final_chunk)

        return chunks

    def _count_tokens(self, text: str) -> int:
        """Считает количество токенов в тексте, используя токенизатор чанкера."""
        tokenizer = getattr(self._chunker, "tokenizer", None)
        if tokenizer is not None:
            try:
                return int(tokenizer.count_tokens(text=text))
            except Exception:  # noqa: BLE001
                pass
        # Fallback: приблизительная оценка
        logger.warning("Токенизатор недоступен или произошла ошибка. Используется fallback оценка токенов (len // 4).")
        return len(text) // 4

    def _create_merged_chunk(
        self,
        buffer: list[dict[str, Any]],
        normalized: NormalizedDocument,
    ) -> Chunk:
        """Собирает итоговый чанк из буфера."""
        # 1. Объединение текста
        full_text = "\n\n".join(item["text"] for item in buffer)

        # 2. Объединение метаданных
        # Берем основу от первого чанка
        base_meta = buffer[0]["meta"].copy()

        # Списки для накопления
        items: list[dict[str, Any]] = []
        
        # Собираем информацию о страницах
        page_indexes: set[int] = set()
        page_names: set[str] = set()
        
        # Для вычисления общего bbox
        min_l, min_t = float("inf"), float("inf")
        max_r, max_b = float("-inf"), float("-inf")
        has_bbox = False

        for item_data in buffer:
            meta = item_data["meta"]
            
            # Формируем item для списка
            item_info: dict[str, Any] = {
                "type": meta.get("type", "text"),
            }
            
            # BBox - собираем и вычисляем общий
            bbox = meta.get("bbox")
            if bbox:
                item_info["bbox"] = bbox
                # Обновляем общий bbox
                min_l = min(min_l, bbox["l"])
                min_t = min(min_t, bbox["t"])
                max_r = max(max_r, bbox["r"])
                max_b = max(max_b, bbox["b"])
                has_bbox = True
                
            # Tokens
            if "tokens" in item_data:
                 item_info["tokens"] = item_data["tokens"]

            # Table Context - извлекаем контекст таблицы
            ctxs = meta.get("table_context")
            if ctxs:
                # Если контекст один (dict), кладем его прямо в item
                # Если список, то берем первый (так как item - это мелкий чанк, там обычно одна таблица)
                # Или оставляем как есть, если структура позволяет
                if isinstance(ctxs, list) and ctxs:
                    item_info["table_context"] = ctxs[0]
                elif isinstance(ctxs, dict):
                    item_info["table_context"] = ctxs
            
            items.append(item_info)
            
            # Page Info - собираем информацию о страницах
            if "page_index" in meta:
                page_indexes.add(meta["page_index"])
            if "page_name" in meta:
                page_names.add(str(meta["page_name"]))

        # Обновляем base_meta
        base_meta["items"] = items
        
        # Устанавливаем общий bbox
        if has_bbox:
            base_meta["bbox"] = {
                "l": min_l,
                "t": min_t,
                "r": max_r,
                "b": max_b,
            }
        else:
            # Если bbox не вычислен, удаляем поле (оно могло остаться от копирования первого чанка)
            base_meta.pop("bbox", None)
            
        # Удаляем поля, которые теперь живут внутри items (чтобы не дублировать и не путать)
        base_meta.pop("table_context", None)
        base_meta.pop("type", None)

        # Обновляем информацию о страницах
        if len(page_indexes) > 1:
             base_meta["page_indexes"] = sorted(list(page_indexes))
        if len(page_names) > 1:
             base_meta["page_names"] = sorted(list(page_names))

        # Пересчитываем токены итогового текста
        base_meta["chunk_tokens"] = self._count_tokens(full_text)

        return Chunk(
            chunk_id="", # Будет установлен в build_chunks
            document_id=normalized.document_id,
            tenant_id=normalized.tenant_id,
            text=full_text,
            modality="text",
            metadata=base_meta,
        )

    def _merge_chunks(
        self,
        dl_chunks: Iterable[BaseChunk],
        normalized: NormalizedDocument,
        max_tokens: int,
    ) -> Iterable[Chunk]:
        """
        Объединяет последовательные чанки с одной страницы, соблюдая лимит токенов.
        """
        # Буфер для накопления текущего объединенного чанка
        buffer: list[dict[str, Any]] = []
        current_tokens = 0
        current_page_index = -1

        separator = "\n\n"
        sep_tokens = self._count_tokens(separator)

        for dl_chunk in dl_chunks:
            # 1. Подготовка данных чанка
            text = self._chunker.contextualize(dl_chunk)
            meta = self._metadata_builder.build(normalized, dl_chunk)
            
            # Используем уже посчитанные токены или считаем сами
            chunk_tokens = meta.get("chunk_tokens")
            if chunk_tokens is None:
                chunk_tokens = self._count_tokens(text)
                meta["chunk_tokens"] = chunk_tokens

            page_index = meta.get("page_index", -1)

            # 2. Проверка условий для сброса буфера
            # - Смена страницы
            # - Переполнение лимита токенов
            is_new_page = (current_page_index != -1) and (page_index != current_page_index)
            will_overflow = (current_tokens + sep_tokens + chunk_tokens) > max_tokens

            if buffer and (is_new_page or will_overflow):
                yield self._create_merged_chunk(buffer, normalized)
                buffer = []
                current_tokens = 0
                current_page_index = -1

            # 3. Добавление в буфер
            if not buffer:
                current_page_index = page_index
                current_tokens = chunk_tokens
            else:
                current_tokens += sep_tokens + chunk_tokens

            buffer.append({
                "text": text,
                "meta": meta,
                "tokens": chunk_tokens,
            })

        # 4. Остаток
        if buffer:
            yield self._create_merged_chunk(buffer, normalized)

    def _cleanup_markdown_none_cells(self, text: str) -> str:
        """Заменяет значения 'None' внутри ячеек markdown-таблиц на пустые строки."""

        return _NONE_CELL_PATTERN.sub(r"\1 \2", text)
