from __future__ import annotations

from loguru import logger
from pathlib import Path
from typing import Any, Iterable

from docling_core.transforms.chunker.base import BaseChunk
from docling_core.types.doc import TableItem
from docling_core.types.doc.document import (
    DocItem,
    DocumentOrigin,
    GroupItem,
    GroupLabel,
)

from core.types import NormalizedDocument




class ChunkMetadataBuilder:
    """Формирует метаданные для Docling-чанков."""

    def build(self, normalized: NormalizedDocument, dl_chunk: BaseChunk) -> dict[str, Any]:
        """Собирает метаданные для одного чанка."""
        doc = normalized.content
        meta: Any | None = getattr(dl_chunk, "meta", None)
        doc_items: list[DocItem] = list(getattr(meta, "doc_items", []) or [])
        
        chunk_meta: dict[str, Any] = {}

        table_context_index: dict[str, Any] | None = None
        normalized_meta = normalized.metadata
        if isinstance(normalized_meta, dict):
            raw_index = normalized_meta.get("table_context_index")
            if isinstance(raw_index, dict):
                table_context_index = raw_index

        document_info = self._collect_document_info(normalized, doc, meta)
        if document_info:
            chunk_meta["document"] = document_info

        page_name = self._find_page_name(doc, doc_items)
        if page_name:
            chunk_meta["page_name"] = page_name

        page_index = self._find_page_index(doc, doc_items)
        if page_index is not None:
            chunk_meta["page_index"] = page_index

        table_context = self._find_table_context(doc, doc_items, table_context_index)
        if table_context:
            chunk_meta["table_context"] = table_context

        # Добавляем bbox и тип контента
        bbox = self._collect_bbox(doc_items)
        if bbox:
            chunk_meta["bbox"] = bbox

        # Определяем тип контента (таблица или текст)
        chunk_meta["type"] = self._identify_type(doc_items)

        return chunk_meta

    def _collect_bbox(self, doc_items: list[DocItem]) -> dict[str, float] | None:
        """
        Вычисляет общий bbox для списка элементов.
        Возвращает словарь {'l': ..., 't': ..., 'r': ..., 'b': ...}.
        """
        # Инициализируем минимальные/максимальные значения
        min_l, min_t = float("inf"), float("inf")
        max_r, max_b = float("-inf"), float("-inf")
        has_bbox = False

        # Проходим по всем элементам и собираем их bbox
        for item in doc_items:
            prov = getattr(item, "prov", None)
            if not prov or not isinstance(prov, list):
                continue
            
            for prov_item in prov:
                if hasattr(prov_item, "bbox") and prov_item.bbox:
                    b = prov_item.bbox
                    # Docling bbox: l, t, r, b (left, top, right, bottom)
                    # Предполагаем, что координаты уже в нужном формате (обычно pt или px)
                    min_l = min(min_l, b.l)
                    min_t = min(min_t, b.t)
                    max_r = max(max_r, b.r)
                    max_b = max(max_b, b.b)
                    has_bbox = True

        if not has_bbox:
            return None

        return {
            "l": min_l,
            "t": min_t,
            "r": max_r,
            "b": max_b,
        }

    def _identify_type(self, doc_items: list[DocItem]) -> str:
        """Определяет тип контента чанка (table или text)."""
        # Если хотя бы один элемент - таблица, считаем весь чанк табличным
        for item in doc_items:
            if isinstance(item, TableItem):
                return "table"
        return "text"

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
        user_filename: str | None = None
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
            # Название документа, введённое пользователем в форме
            raw_user_filename = metadata_dict.get("user_filename")
            if isinstance(raw_user_filename, str) and raw_user_filename.strip():
                user_filename = raw_user_filename.strip()

        doc_fields: dict[str, Any] = {}
        if origin is not None:
            filename = getattr(origin, "filename", None)
            if filename:
                doc_fields["filename"] = filename
            mimetype = getattr(origin, "mimetype", None)
            if mimetype:
                doc_fields["mimetype"] = mimetype
            uri = getattr(origin, "uri", None)
            if uri:
                doc_fields["uri"] = str(uri)
            binary_hash = getattr(origin, "binary_hash", None)
            if binary_hash is not None:
                doc_fields["binary_hash"] = str(binary_hash)
        if doc is not None and hasattr(doc, "pages"):
            try:
                doc_fields["page_count"] = len(getattr(doc, "pages"))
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

        # Приоритет имён: user_filename > original_basename > doc_name > filename
        preferred_name = (
            user_filename
            or original_basename
            or doc_name
            or (doc_fields.get("filename") if doc_fields else None)
        )
        if not preferred_name:
            preferred_name = fallback_title or normalized.document_id

        if user_filename:
            doc_fields["user_filename"] = user_filename
        if original_filename:
            doc_fields["original_filename"] = original_filename
        if original_basename:
            doc_fields["original_basename"] = original_basename

        if doc_fields:
            info.update(doc_fields)
        return info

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

    def _find_page_index(self, doc: Any, doc_items: list[DocItem]) -> int | None:
        """Возвращает 0-based индекс страницы для чанка."""
        for item in doc_items:
            prov = getattr(item, "prov", None)
            if prov and isinstance(prov, list) and prov:
                # Берем page_no из первого provenance. В Docling page_no 1-based.
                page_no = getattr(prov[0], "page_no", None)
                if isinstance(page_no, int) and page_no > 0:
                    return page_no - 1
        return None

    def _find_table_context(
        self,
        doc: Any,
        doc_items: list[DocItem],
        table_context_index: dict[str, Any] | None,
    ) -> dict[str, Any] | list[dict[str, Any]] | None:
        """Возвращает контекст таблицы (или список контекстов) для чанка.

        Ищет ближайший TableItem среди предков doc_items и извлекает из его
        FloatingMeta все поля с префиксом "table_ctx__" (включая bbox_cells и caption).
        Если чанк объединяет несколько разных таблиц (merge_peers), вернёт список уникальных контекстов.
        """

        if doc is None:
            return None

        contexts: list[dict[str, Any]] = []
        seen_hashes: set[str] = set()

        for item in doc_items:
            found_context = None

            # Сначала проверяем сам элемент: chunk для таблиц обычно ссылается
            # напрямую на TableItem, а у него уже есть нужный FloatingMeta.
            if isinstance(item, TableItem):
                found_context = self._extract_table_context(item, table_context_index)

            # Если элемент не таблица, пытаемся найти таблицу среди его предков.
            if not found_context:
                for ancestor in self._iter_item_ancestors(doc, item):
                    if not isinstance(ancestor, TableItem):
                        continue

                    context = self._extract_table_context(ancestor, table_context_index)
                    if context:
                        found_context = context
                        break

            if found_context:
                # Используем строковое представление как уникальный ключ
                ctx_hash = str(found_context)
                if ctx_hash not in seen_hashes:
                    seen_hashes.add(ctx_hash)
                    contexts.append(found_context)

        if not contexts:
            return None

        if len(contexts) == 1:
            return contexts[0]

        return contexts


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

    def _make_table_key(self, table: TableItem) -> str:
        """
        Создает уникальный ключ таблицы на основе ref и bbox координат.
        
        Bbox координаты критичны для различения таблиц на одном листе,
        которые могут иметь одинаковый self_ref.
        """
        table_ref = getattr(table, "self_ref", None)
        prov = getattr(table, "prov", None)
        
        # Добавляем bbox для уникальности
        # prov - это список ProvenanceItem, берем первый
        bbox_key = ""
        if prov and isinstance(prov, list) and len(prov) > 0:
            prov_item = prov[0]
            if hasattr(prov_item, "bbox"):
                bbox = prov_item.bbox
                # Округляем до целых для консистентности
                bbox_key = f"#{bbox.l:.0f},{bbox.t:.0f},{bbox.r:.0f},{bbox.b:.0f}"
        
        if table_ref is None:
            return f"table:{id(table)}{bbox_key}"
        
        return f"{table_ref}{bbox_key}"


    def _extract_table_context(
        self,
        table: TableItem,
        table_context_index: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        """Возвращает контекст таблицы из внешнего индекса или FloatingMeta."""

        if table_context_index:
            context = table_context_index.get(self._make_table_key(table))
            if context:
                return context

        meta = getattr(table, "meta", None)
        if meta is None:
            return None

        return self._extract_table_ctx_from_meta(meta)

    def _extract_table_ctx_from_meta(self, meta: Any) -> dict[str, Any] | None:
        """Извлекает все поля FloatingMeta с префиксом document_ctx__ и нормализует ключи."""

        if hasattr(meta, "model_dump"):
            try:
                raw: Any = meta.model_dump()
            except Exception:  # noqa: BLE001
                raw = getattr(meta, "__dict__", {})
        else:
            raw = getattr(meta, "__dict__", {})

        if not isinstance(raw, dict):
            return None

        prefix = "document_ctx__"
        context: dict[str, Any] = {}
        for key, value in raw.items():
            if not isinstance(key, str) or not key.startswith(prefix):
                continue
            short_key = key[len(prefix) :]
            context[short_key] = value

        return context or None
