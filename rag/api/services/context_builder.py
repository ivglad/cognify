"""
Модуль построения контекста для LLM.

Отвечает за группировку и склейку чанков перед отправкой в LLM,
включая оптимизацию табличных чанков (удаление дублирующихся шапок).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from api import schemas


@dataclass(slots=True)
class TableKey:
    """Уникальный ключ таблицы для группировки чанков."""
    document_id: str
    header_hash: int
    caption_hash: int
    
    def __hash__(self) -> int:
        return hash((self.document_id, self.header_hash, self.caption_hash))
    
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, TableKey):
            return False
        return (
            self.document_id == other.document_id
            and self.header_hash == other.header_hash
            and self.caption_hash == other.caption_hash
        )


@dataclass(slots=True)
class TableContext:
    """Контекст таблицы: header и caption для вырезания из текста."""
    header_text: str | None = None
    caption_text: str | None = None


@dataclass(slots=True)
class ChunkGroup:
    """Группа чанков одной таблицы."""
    chunks: list[schemas.SearchResultChunk] = field(default_factory=list)
    table_context: TableContext | None = None
    

class TableChunkGrouper:
    """
    Группировщик чанков по принадлежности к одной таблице.
    
    Использует document_id + hash(header) + hash(caption) для идентификации таблицы.
    """
    
    def group(
        self,
        chunks: Sequence[schemas.SearchResultChunk],
    ) -> tuple[list[schemas.SearchResultChunk], dict[TableKey, ChunkGroup]]:
        """
        Разделяет чанки на текстовые и табличные группы.
        
        Args:
            chunks: Список чанков после реранкинга.
            
        Returns:
            Кортеж (текстовые_чанки, словарь_табличных_групп).
        """
        text_chunks: list[schemas.SearchResultChunk] = []
        table_groups: dict[TableKey, ChunkGroup] = {}
        
        for chunk in chunks:
            table_info = self._extract_table_info(chunk)
            
            if table_info is None:
                # Не табличный чанк — добавляем в текстовые
                text_chunks.append(chunk)
                continue
            
            table_key, table_context = table_info
            
            if table_key not in table_groups:
                table_groups[table_key] = ChunkGroup(
                    chunks=[],
                    table_context=table_context,
                )
            
            table_groups[table_key].chunks.append(chunk)
        
        return text_chunks, table_groups
    
    def _extract_table_info(
        self,
        chunk: schemas.SearchResultChunk,
    ) -> tuple[TableKey, TableContext] | None:
        """
        Извлекает информацию о таблице из метаданных чанка.
        
        Returns:
            Кортеж (ключ_таблицы, контекст_таблицы) или None если это не таблица.
        """
        metadata = chunk.metadata
        if not isinstance(metadata, Mapping):
            return None
        
        # Извлекаем items с table_context
        items = metadata.get("items")
        if not items or not isinstance(items, list):
            return None
        
        # Ищем первый item с table_context (определяем таблицу по его наличию)
        header_text: str | None = None
        caption_text: str | None = None
        
        for item in items:
            if not isinstance(item, Mapping):
                continue
            
            table_context = item.get("table_context")
            if not isinstance(table_context, Mapping):
                continue
            
            # Извлекаем header
            header = table_context.get("header")
            if isinstance(header, Mapping):
                header_text = header.get("text")
                if not isinstance(header_text, str):
                    header_text = None
            
            # Извлекаем caption
            caption = table_context.get("caption")
            if isinstance(caption, Mapping):
                caption_text = caption.get("text")
                if not isinstance(caption_text, str):
                    caption_text = None
            
            # Нашли table_context — прекращаем поиск
            if header_text or caption_text:
                break
        
        # Если нет ни header, ни caption — это не таблица или не можем идентифицировать
        if not header_text and not caption_text:
            return None
        
        # Формируем ключ таблицы
        table_key = TableKey(
            document_id=chunk.document_id,
            header_hash=hash(header_text) if header_text else 0,
            caption_hash=hash(caption_text) if caption_text else 0,
        )
        
        table_context = TableContext(
            header_text=header_text,
            caption_text=caption_text,
        )
        
        return table_key, table_context


class TableChunkMerger:
    """
    Объединяет чанки одной таблицы, удаляя дублирующиеся шапки и заголовки.
    
    Первый чанк (по релевантности) сохраняет полный текст,
    из остальных вырезаются header и caption.
    """
    
    def merge(
        self,
        group: ChunkGroup,
    ) -> schemas.SearchResultChunk:
        """
        Объединяет чанки группы в один.
        
        Args:
            group: Группа чанков одной таблицы.
            
        Returns:
            Объединённый чанк с удалёнными дубликатами шапки.
        """
        chunks = group.chunks
        
        if len(chunks) == 1:
            return chunks[0]
        
        # Главный чанк — первый по порядку (уже отсортирован по релевантности после реранка)
        main_chunk = chunks[0]
        table_context = group.table_context
        
        # Собираем текст: главный чанк полностью + хвосты остальных
        merged_parts: list[str] = [main_chunk.text]
        
        for chunk in chunks[1:]:
            tail = self._extract_tail(chunk.text, table_context)
            if tail:
                merged_parts.append(tail)
        
        merged_text = "\n".join(merged_parts)
        
        # Создаём новый чанк на основе главного
        return schemas.SearchResultChunk(
            chunk_id=main_chunk.chunk_id,
            document_id=main_chunk.document_id,
            tenant_id=main_chunk.tenant_id,
            text=merged_text,
            modality=main_chunk.modality,
            metadata=dict(main_chunk.metadata),
            score=main_chunk.score,
        )
    
    def _extract_tail(
        self,
        text: str,
        table_context: TableContext | None,
    ) -> str:
        """
        Извлекает хвост текста, удаляя header и caption.
        
        Args:
            text: Исходный текст чанка.
            table_context: Контекст таблицы с header и caption.
            
        Returns:
            Текст без дублирующихся header и caption.
        """
        if not table_context:
            return text
        
        result = text
        
        # Удаляем caption (обёрнут в **caption_text**)
        if table_context.caption_text:
            caption_wrapped = f"**{table_context.caption_text}**"
            result = self._remove_prefix(result, caption_wrapped)
        
        # Удаляем header
        if table_context.header_text:
            result = self._remove_prefix(result, table_context.header_text)
        
        return result.strip()
    
    def _remove_prefix(self, text: str, prefix: str) -> str:
        """
        Удаляет префикс из текста, если он присутствует.
        
        Учитывает возможные пробелы и переносы строк вокруг префикса.
        """
        if not prefix:
            return text
        
        stripped = text.lstrip()
        
        if stripped.startswith(prefix):
            # Удаляем префикс и возможные переносы строк после него
            after_prefix = stripped[len(prefix):].lstrip("\n")
            return after_prefix
        
        return text


class ContextPlanner:
    """
    Планировщик контекста для LLM.
    
    Оптимизирует список чанков перед формированием промпта:
    - Группирует табличные чанки по принадлежности к одной таблице
    - Объединяет чанки одной таблицы, удаляя дублирующиеся шапки
    - Сохраняет порядок по релевантности
    """
    
    def __init__(self) -> None:
        self._grouper = TableChunkGrouper()
        self._merger = TableChunkMerger()
    
    def optimize(
        self,
        chunks: Sequence[schemas.SearchResultChunk],
    ) -> list[schemas.SearchResultChunk]:
        """
        Оптимизирует список чанков для контекста LLM.
        
        Args:
            chunks: Список чанков после реранкинга (отсортирован по релевантности).
            
        Returns:
            Оптимизированный список чанков с объединёнными таблицами.
        """
        if not chunks:
            return []
        
        # Группируем чанки
        text_chunks, table_groups = self._grouper.group(chunks)
        
        # Объединяем табличные группы
        merged_tables: dict[TableKey, schemas.SearchResultChunk] = {}
        for table_key, group in table_groups.items():
            merged_tables[table_key] = self._merger.merge(group)
        
        # Восстанавливаем порядок по релевантности
        result = self._restore_order(chunks, text_chunks, table_groups, merged_tables)
        
        return result
    
    def _restore_order(
        self,
        original_chunks: Sequence[schemas.SearchResultChunk],
        text_chunks: list[schemas.SearchResultChunk],
        table_groups: dict[TableKey, ChunkGroup],
        merged_tables: dict[TableKey, schemas.SearchResultChunk],
    ) -> list[schemas.SearchResultChunk]:
        """
        Восстанавливает порядок чанков по релевантности.
        
        Объединённая таблица занимает позицию первого чанка этой таблицы
        в исходном отсортированном списке.
        """
        result: list[schemas.SearchResultChunk] = []
        seen_tables: set[TableKey] = set()
        text_chunks_set = set(id(c) for c in text_chunks)
        
        # Создаём обратный индекс: chunk_id -> table_key
        chunk_to_table: dict[str, TableKey] = {}
        for table_key, group in table_groups.items():
            for chunk in group.chunks:
                chunk_to_table[chunk.chunk_id] = table_key
        
        for chunk in original_chunks:
            if id(chunk) in text_chunks_set:
                # Текстовый чанк — добавляем как есть
                result.append(chunk)
            elif chunk.chunk_id in chunk_to_table:
                # Табличный чанк
                table_key = chunk_to_table[chunk.chunk_id]
                
                if table_key not in seen_tables:
                    # Первое вхождение таблицы — добавляем объединённый чанк
                    seen_tables.add(table_key)
                    result.append(merged_tables[table_key])
                # Остальные чанки этой таблицы пропускаем
        
        return result


# Синглтон для использования в роутах
_context_planner: ContextPlanner | None = None


def get_context_planner() -> ContextPlanner:
    """Возвращает экземпляр ContextPlanner (singleton)."""
    global _context_planner
    if _context_planner is None:
        _context_planner = ContextPlanner()
    return _context_planner
