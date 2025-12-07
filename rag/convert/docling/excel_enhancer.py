from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence
from urllib.parse import unquote, urlparse

from docling_core.types.doc import BoundingBox, DoclingDocument, FloatingMeta, TableItem
from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet

from loguru import logger


@dataclass(slots=True)
class TableRegion:
    """Описывает положение таблицы на листе Excel."""

    table: TableItem
    sheet_index: int
    left: int
    top: int
    right: int
    bottom: int


def enhance_excel_tables(document: DoclingDocument, source_uri: str) -> dict[str, dict[str, Any]]:
    """Возвращает индекс контекстов таблиц (caption и пр.), не модифицируя текст Docling.

    Каждая запись словаря описывает дополнительные данные по таблице, которые
    дальше будут добавлены в chunk.metadata, но не попадут в chunk.text.
    """

    logger.info("Docling excel_enhancer: обработка документа", uri=source_uri)

    # Разрешаем локальный путь к файлу
    source_path = _resolve_local_path(source_uri)
    if source_path is None or source_path.suffix.lower() != ".xlsx":
        return {}

    # Собираем все таблицы из документа с их координатами
    table_regions = list(_collect_table_regions(document))
    if not table_regions:
        return {}

    # Открываем Excel-файл для чтения данных
    # Отключаем read_only для доступа к merged_cells (важно для детекции header)
    workbook = load_workbook(filename=str(source_path), data_only=True, read_only=False)
    sheet_names = workbook.sheetnames

    # Индексируем регионы по листам для оптимизации поиска (O(N^2) -> O(Sum(Ni^2)))
    regions_by_sheet: dict[int, list[TableRegion]] = {}
    for r in table_regions:
        regions_by_sheet.setdefault(r.sheet_index, []).append(r)

    # Кэш для _collect_row_values: устраняет дублирующие вызовы при проверке пересечений
    row_cache: dict[tuple[str, int, int, int], dict] = {}

    context_index: dict[str, dict[str, Any]] = {}

    # Обрабатываем каждую таблицу
    for region in table_regions:
        if not (0 <= region.sheet_index < len(sheet_names)):
            continue
        sheet = workbook[sheet_names[region.sheet_index]]
        
        # Подставляем гиперссылки в текст таблицы до сериализации Docling
        _apply_hyperlinks_to_table(region, sheet)
        
        # Индексируем merged cells для текущего листа (оптимизация O(1) доступа)
        # Строим индекс только один раз для листа (можно кэшировать, но sheets меняются в цикле)
        # Так как мы идем по таблицам, а не листам, индекс придется строить для каждой таблицы или кэшировать.
        # Для простоты и надежности (листы могут повторяться) построим локальный индекс для используемых строк,
        # но эффективнее построить полный индекс листа один раз.
        # Оптимизация: кэшируем индекс merged cells для листа
        if not hasattr(sheet, "_merged_ranges_index"):
            merged_ranges_by_row = defaultdict(list)
            if hasattr(sheet, "merged_cells"):
                for rng in sheet.merged_cells.ranges:
                    for r in range(rng.min_row, rng.max_row + 1):
                        merged_ranges_by_row[r].append(rng)
            setattr(sheet, "_merged_ranges_index", merged_ranges_by_row)
        
        merged_ranges_by_row = getattr(sheet, "_merged_ranges_index")

        _store_table_metadata(region)
        
        # Извлекаем шапку таблицы
        header_meta = _extract_table_header_smart(sheet, region, merged_ranges_by_row)
        
        is_fake_header = False
        if header_meta:
            # Проверяем, не является ли header "фейковым" (объединенная ячейка-заголовок)
            if _is_fake_header(header_meta):
                is_fake_header = True
                # Fake Header -> превращаем в Caption
                # Используем ПЕРВОЕ значение из values как caption (чтобы не было дублей "Title | Title")
                # _is_fake_header гарантирует, что values существует и все значения одинаковы
                caption_text = str(header_meta["values"][0]).strip()
                caption_meta = {
                    "text": caption_text,
                    "bbox_cells": header_meta.get("bbox_cells"),
                }
                _store_caption_metadata(context_index, region.table, caption_meta)
            else:
                # Real Header -> сохраняем как header
                _store_header_metadata(context_index, region.table, header_meta)
        
        # Ищем caption выше ТОЛЬКО если не нашли Fake Header (который стал caption)
        # Если Fake Header найден, мы считаем его истинным заголовком и не ищем мусор выше.
        if not is_fake_header:
            sheet_regions = regions_by_sheet.get(region.sheet_index, [])
            caption_meta = _extract_caption_meta(
                sheet, region, sheet_regions, workbook, row_cache, merged_ranges_by_row
            )
            if caption_meta:
                _store_caption_metadata(context_index, region.table, caption_meta)

    return context_index


def _is_fake_header(header_meta: dict[str, Any]) -> bool:
    """
    Проверяет, является ли header "фейковым" (результатом парсинга merged cell).
    
    Признаки:
    1. Есть список values.
    2. В списке больше 1 элемента.
    3. Все элементы списка идентичны.
    """
    values = header_meta.get("values")
    if isinstance(values, list) and len(values) > 1:
        # Приводим к строкам и сравниваем
        first = str(values[0]).strip()
        return all(str(v).strip() == first for v in values)
    return False


def _resolve_local_path(uri: str) -> Path | None:
    """Преобразует URI источника в локальный путь, если это возможно."""

    parsed = urlparse(uri)
    if parsed.scheme in ("", "file"):
        raw_path = parsed.path if parsed.scheme == "file" else uri
        path = Path(unquote(raw_path))
        return path if path.exists() else None
    return None


def _collect_table_regions(document: DoclingDocument) -> Iterable[TableRegion]:
    """Собирает все таблицы с их координатами из Docling документа."""

    for element, _level in document.iterate_items():
        if not isinstance(element, TableItem) or not element.prov:
            continue
        prov_entry = element.prov[0]
        bbox = _extract_bbox(prov_entry)
        page_no = _extract_page_no(prov_entry)
        if bbox is None or page_no is None:
            continue
        left, top, right, bottom = _bbox_to_cells(bbox)
        yield TableRegion(
            table=element,
            sheet_index=page_no - 1,
            left=left,
            top=top,
            right=right,
            bottom=bottom,
        )


def _extract_bbox(prov_entry: object) -> BoundingBox | None:
    """Извлекает bbox из провенанс-записи."""
    bbox = getattr(prov_entry, "bbox", None)
    if isinstance(bbox, BoundingBox):
        return bbox
    return None


def _extract_page_no(prov_entry: object) -> int | None:
    """Извлекает номер страницы из провенанс-записи."""
    page_no = getattr(prov_entry, "page_no", None)
    if isinstance(page_no, int):
        return page_no
    page = getattr(prov_entry, "page", None)
    return page if isinstance(page, int) else None


def _bbox_to_cells(bbox: BoundingBox) -> tuple[int, int, int, int]:
    """Преобразует bbox в координаты ячеек Excel."""
    return int(bbox.l), int(bbox.t), int(bbox.r), int(bbox.b)


def _store_table_metadata(region: TableRegion) -> None:
    """Гарантирует наличие FloatingMeta у таблицы."""
    _ensure_table_meta(region.table)


def _extract_caption_meta(
    sheet: Worksheet,
    region: TableRegion,
    all_regions: Sequence[TableRegion],
    workbook: Any,
    row_cache: dict[tuple[str, int, int, int], dict],
    merged_ranges_by_row: dict[int, list] | None = None,
) -> dict | None:
    """Извлекает caption (заголовок) над таблицей."""
    candidate_rows = _candidate_caption_rows(
        region, all_regions, sheet, workbook, row_cache, merged_ranges_by_row
    )
    if not candidate_rows:
        return None

    lines: list[dict] = []
    for row_idx in candidate_rows:
        row_data = _collect_row_values_cached(
            sheet, row_idx, region.left, region.right, row_cache, merged_ranges_by_row
        )
        if not row_data["text"]:
            continue
        lines.append(row_data)

    if not lines:
        return None

    min_row = min(line["row_index"] for line in lines)
    max_row = max(line["row_index"] for line in lines) + 1
    return {
        "text": "\n".join(line["text"] for line in lines),
        "bbox_cells": {
            "l": region.left,
            "t": min_row,
            "r": region.right,
            "b": max_row,
        },
        "lines": lines,
    }


def _candidate_caption_rows(
    region: TableRegion,
    all_regions: Sequence[TableRegion],
    sheet: Worksheet,
    workbook: Any,
    row_cache: dict[tuple[str, int, int, int], dict],
    merged_ranges_by_row: dict[int, list] | None = None,
) -> list[int]:
    """Находит строки-кандидаты для caption над таблицей."""
    rows: list[int] = []
    for offset in (1, 2):
        row_idx = region.top - offset
        if row_idx < 0:
            continue
        if _row_overlaps_other_table(
            row_idx, region, all_regions, sheet, workbook, row_cache, merged_ranges_by_row
        ):
            continue
        rows.append(row_idx)
    return rows


def _row_overlaps_other_table(
    row_idx: int,
    region: TableRegion,
    all_regions: Sequence[TableRegion],
    sheet: Worksheet,
    workbook: Any,
    row_cache: dict[tuple[str, int, int, int], dict],
    merged_ranges_by_row: dict[int, list] | None = None,
) -> bool:
    """Проверяет, пересекается ли строка с другими таблицами."""
    for other in all_regions:
        if other is region or other.sheet_index != region.sheet_index:
            continue

        # Строка считается «чужой» только если она лежит внутри другой таблицы,
        # которая целиком находится *выше* текущей. Это защищает от ситуации,
        # когда у нас просто две таблицы подряд без пустой строки между ними,
        # и последняя строка верхней таблицы не должна становиться caption
        # для нижней.
        same_row_band = other.top <= row_idx < other.bottom
        if not same_row_band:
            continue

        # Если нижняя граница другой таблицы не ниже верха текущей,
        # значит она либо перекрывает текущую по высоте, либо начинается
        # не выше – такие «вертикальные легенды» мы разрешаем использовать
        # как caption.
        if other.bottom > region.top:
            continue

        same_col_band = not (other.right <= region.left or other.left >= region.right)
        if same_col_band:
            return True

    # Дополнительная проверка: ищем таблицу, которая закончилась прямо перед row_idx
    # (или чуть выше), и проверяем, не дублирует ли row_idx её последнюю строку.

    row_values = _collect_row_values_cached(
        sheet, row_idx, region.left, region.right, row_cache, merged_ranges_by_row
    )
    row_text = row_values.get("text", "").strip()
    if not row_text:
        return False

    for other in all_regions:
        if other is region or other.sheet_index != region.sheet_index:
            continue

        # Проверяем таблицы, которые находятся ВЫШЕ кандидата или заканчиваются на нем
        if other.bottom <= row_idx + 1: # Таблица заканчивается до или на этой строке (если row_idx вне ее)
             # Если таблица "над" нами (учитывая колонки)
            col_intersect = not (other.right <= region.left or other.left >= region.right)
            if col_intersect:
                # Берем последнюю строку той таблицы
                last_row_idx = other.bottom - 1
                # Читаем значения в координатах ТОЙ таблицы (используем кэш)
                last_row_values = _collect_row_values_cached(
                    sheet, last_row_idx, other.left, other.right, row_cache, merged_ranges_by_row
                )
                last_row_text = last_row_values.get("text", "").strip()

                # Сравнение: если текст кандидата (в ширине region) совпадает
                # с текстом последней строки другой таблицы (в ширине other),
                # считаем это дублем.
                if last_row_text and last_row_text == row_text:
                     return True

    return False


def _collect_row_values_cached(
    sheet: Worksheet,
    row_idx: int,
    left: int,
    right: int,
    cache: dict[tuple[str, int, int, int], dict],
    merged_ranges_by_row: dict[int, list] | None = None,
) -> dict:
    """Кэширующая обертка для _collect_row_values."""
    cache_key = (sheet.title, row_idx, left, right)
    if cache_key not in cache:
        cache[cache_key] = _collect_row_values(
            sheet, row_idx, left, right, merged_ranges_by_row
        )
    return cache[cache_key]


def _collect_row_values(
    sheet: Worksheet,
    row_idx: int,
    left: int,
    right: int,
    merged_ranges_by_row: dict[int, list] | None = None,
) -> dict:
    """Собирает значения ячеек строки с указанным диапазоном колонок."""
    excel_row = row_idx + 1
    values: list[str] = []
    bold_count = 0
    non_empty = 0

    # Получаем диапазоны merged cells для текущей строки (оптимизация)
    relevant_ranges = merged_ranges_by_row.get(excel_row, []) if merged_ranges_by_row else []

    # Прямой доступ к ячейкам быстрее, чем iter_rows для одной строки
    for col_idx in range(left, right):
        cell = sheet.cell(excel_row, col_idx + 1)
        
        # Проверяем, не является ли ячейка частью merged range
        # Если да, и это не главная ячейка, значение будет None, нужно брать из главной
        cell_value = cell.value
        if cell_value is None and relevant_ranges:
            for rng in relevant_ranges:
                # Проверяем попадание колонки в диапазон
                if rng.min_col <= (col_idx + 1) <= rng.max_col:
                    # Это merged cell! Берем значение из главной ячейки (min_row, min_col)
                    # Важно: merged_ranges_by_row содержит диапазоны, затрагивающие эту строку.
                    # Главная ячейка всегда (min_row, min_col).
                    main_cell = sheet.cell(rng.min_row, rng.min_col)
                    cell_value = main_cell.value
                    break

        text = _normalize_cell_value(cell_value)
        if text:
            non_empty += 1
            values.append(text)
            # Проверяем bold форматирование
            if cell.font and cell.font.bold:
                bold_count += 1

    return {
        "row_index": row_idx,
        "text": " | ".join(values).strip(),
        "non_empty": non_empty,
        "bold": bold_count,
    }


def _normalize_cell_value(value: object) -> str:
    """Нормализует значение ячейки в строку."""
    if value is None:
        return ""
    return str(value).strip()


def _extract_cell_hyperlink_url(cell: Any) -> str | None:
    """Возвращает URL гиперссылки из ячейки, если она задана."""
    hyperlink = getattr(cell, "hyperlink", None)
    if hyperlink is None:
        return None
    
    # openpyxl.Hyperlink хранит target для внешних ссылок, location/ref — для внутренних.
    if isinstance(hyperlink, str):
        candidate = hyperlink.strip()
        return candidate or None
    
    for attr in ("target", "location", "ref"):
        value = getattr(hyperlink, attr, None)
        if isinstance(value, str):
            candidate = value.strip()
            if candidate:
                return candidate
    return None


def _build_hyperlink_display_text(display_text: str, url: str) -> str:
    """Формирует итоговый текст ячейки с подстановкой ссылки."""
    safe_text = (display_text or "").strip()
    safe_url = (url or "").strip()
    if not safe_url:
        return safe_text
    if not safe_text:
        return safe_url
    
    # Избегаем дублирования, если ссылка уже присутствует в тексте.
    if safe_url in safe_text:
        return safe_text
    
    return f"{safe_text} ({safe_url})"


def _apply_hyperlinks_to_table(region: TableRegion, sheet: Worksheet) -> None:
    """Инлайнит гиперссылки Excel в текст ячеек Docling-таблицы."""
    table = region.table
    data = getattr(table, "data", None)
    grid = getattr(data, "grid", None)
    if not grid or not isinstance(grid, list):
        return
    
    for row_idx, row in enumerate(grid):
        if not isinstance(row, list):
            continue
        
        excel_row = region.top + row_idx + 1  # openpyxl использует 1-based индексы
        for col_idx, cell in enumerate(row):
            excel_col = region.left + col_idx + 1
            try:
                excel_cell = sheet.cell(excel_row, excel_col)
            except Exception:
                continue
            
            url = _extract_cell_hyperlink_url(excel_cell)
            if not url:
                continue
            
            original_text = getattr(cell, "text", "") or ""
            final_text = _build_hyperlink_display_text(original_text, url)
            if final_text != original_text:
                cell.text = final_text


def _extract_table_header_smart(
    sheet: Worksheet,
    region: TableRegion,
    merged_ranges_by_row: dict[int, list] | None = None,
) -> dict[str, Any] | None:
    """
    Интеллектуальное определение шапки таблицы.
    
    Использует множество эвристик для определения шапки:
    - форматирование (bold, заливка) - приоритет 1
    - типы данных (текст vs числа) - приоритет 2
    - merged cells - приоритет 3 (только для не-readonly)
    
    Оптимизация: методы вызываются по приоритету, останавливаемся на первом надежном.
    Возвращает наиболее надежный результат или None.
    """
    # Приоритет 1: форматирование (самый надежный для styled таблиц)
    by_formatting = _extract_table_header_by_formatting(sheet, region, merged_ranges_by_row)
    if by_formatting:
        by_formatting["detection_method"] = "formatting"
        # Если нашли форматирование - это достаточно надежно, возвращаем сразу
        return by_formatting
    
    # Приоритет 2: типы данных (работает для unstyled таблиц)
    by_types = _extract_table_header_by_data_types(sheet, region, merged_ranges_by_row)
    if by_types:
        by_types["detection_method"] = "data_types"
        return by_types
    
    # Приоритет 3: merged cells (только если sheet не readonly)
    # Проверяем hasattr чтобы не вызывать функцию зря для readonly
    if hasattr(sheet, "merged_cells"):
        by_merged = _detect_header_by_merged_cells(sheet, region, merged_ranges_by_row)
        if by_merged:
            by_merged["detection_method"] = "merged_cells"
            return by_merged
    
    # Fallback - просто первая строка
    result = _extract_table_header_simple(sheet, region, merged_ranges_by_row)
    if result:
        result["detection_method"] = "simple_fallback"
    return result


def _extract_table_header_simple(
    sheet: Worksheet,
    region: TableRegion,
    merged_ranges_by_row: dict[int, list] | None = None,
) -> dict[str, Any] | None:
    """
    Простое определение шапки - первая строка таблицы.
    
    Используется как fallback, когда другие методы не сработали.
    """
    if region.bottom <= region.top:
        return None
    
    # Берем первую строку таблицы
    header_row_idx = region.top
    header_data = _collect_row_values(
        sheet, header_row_idx, region.left, region.right, merged_ranges_by_row
    )
    
    if not header_data["text"]:
        return None
    
    # Собираем отдельные значения ячеек
    headers: list[str] = []
    excel_row = header_row_idx + 1
    for col_idx in range(region.left, region.right):
        cell = sheet.cell(excel_row, col_idx + 1)
        
        # Разрешение merged cells
        cell_value = cell.value
        relevant_ranges = merged_ranges_by_row.get(excel_row, []) if merged_ranges_by_row else []
        if cell_value is None and relevant_ranges:
            for rng in relevant_ranges:
                if rng.min_col <= (col_idx + 1) <= rng.max_col:
                    main_cell = sheet.cell(rng.min_row, rng.min_col)
                    cell_value = main_cell.value
                    break
        
        value = _normalize_cell_value(cell_value)
        headers.append(value)
    
    return {
        "text": header_data["text"],
        "values": headers,
        "row_count": 1,
        "bbox_cells": {
            "l": region.left,
            "t": header_row_idx,
            "r": region.right,
            "b": header_row_idx + 1,
        },
    }


def _extract_table_header_by_formatting(
    sheet: Worksheet,
    region: TableRegion,
    merged_ranges_by_row: dict[int, list] | None = None,
) -> dict[str, Any] | None:
    """
    Определяет шапку по форматированию (bold, заливка, границы).
    
    Поддерживает многострочные заголовки. Сканирует до 3 первых строк,
    считая строки с >50% bold или filled ячеек частью шапки.
    """
    header_rows: list[dict[str, Any]] = []
    max_header_scan = min(3, region.bottom - region.top)
    
    for offset in range(max_header_scan):
        row_idx = region.top + offset
        
        # Собираем метрики форматирования
        bold_count = 0
        filled_count = 0
        total_cells = 0
        
        for col_idx in range(region.left, region.right):
            cell = sheet.cell(row_idx + 1, col_idx + 1)
            total_cells += 1
            
            # Проверяем bold
            if cell.font and cell.font.bold:
                bold_count += 1
            
            # Проверяем заливку
            if cell.fill and cell.fill.patternType and cell.fill.patternType != "none":
                filled_count += 1
        
        # Если >80% ячеек bold - это строка шапки
        # Заливку (filled_count) не учитываем, так как она часто используется для данных
        is_header_row = (bold_count > total_cells * 0.8)
        
        if is_header_row:
            row_data = _collect_row_values(
                sheet, row_idx, region.left, region.right, merged_ranges_by_row
            )
            if row_data["text"]:
                header_rows.append({
                    "row_index": row_idx,
                    "text": row_data["text"],
                    "bold_count": bold_count,
                    "filled_count": filled_count,
                })
        else:
            # Как только встретили строку без форматирования - заканчиваем
            break
    
    if not header_rows:
        return None
    
    # Собираем все значения header cells
    all_headers: list[str] = []
    min_row = min(h["row_index"] for h in header_rows)
    max_row = max(h["row_index"] for h in header_rows) + 1
    
    for row_idx in range(min_row, max_row):
        for col_idx in range(region.left, region.right):
            cell = sheet.cell(row_idx + 1, col_idx + 1)
            
            # Разрешение merged cells
            cell_value = cell.value
            relevant_ranges = merged_ranges_by_row.get(row_idx + 1, []) if merged_ranges_by_row else []
            if cell_value is None and relevant_ranges:
                for rng in relevant_ranges:
                    if rng.min_col <= (col_idx + 1) <= rng.max_col:
                        main_cell = sheet.cell(rng.min_row, rng.min_col)
                        cell_value = main_cell.value
                        break
            
            value = _normalize_cell_value(cell_value)
            if value:  # Добавляем только непустые значения
                all_headers.append(value)
    
    return {
        "text": "\n".join(h["text"] for h in header_rows),
        "values": all_headers,
        "rows": header_rows,
        "row_count": len(header_rows),
        "bbox_cells": {
            "l": region.left,
            "t": min_row,
            "r": region.right,
            "b": max_row,
        },
    }


def _extract_table_header_by_data_types(
    sheet: Worksheet,
    region: TableRegion,
    merged_ranges_by_row: dict[int, list] | None = None,
) -> dict[str, Any] | None:
    """
    Определяет шапку по изменению типов данных.
    
    Принцип: header обычно текстовый, данные - числовые/даты.
    Ищет переход от преимущественно текстовых строк к числовым.
    """
    if region.bottom - region.top < 2:
        return None
    
    # Анализируем первые несколько строк
    type_profiles: list[dict[str, Any]] = []
    
    for offset in range(min(3, region.bottom - region.top)):
        row_idx = region.top + offset
        
        text_count = 0
        number_count = 0
        date_count = 0
        empty_count = 0
        
        for col_idx in range(region.left, region.right):
            cell = sheet.cell(row_idx + 1, col_idx + 1)
            
            if cell.value is None or str(cell.value).strip() == "":
                empty_count += 1
            elif isinstance(cell.value, (int, float)):
                number_count += 1
            elif hasattr(cell.value, "date"):  # datetime
                date_count += 1
            else:
                text_count += 1
        
        type_profiles.append({
            "row_index": row_idx,
            "text": text_count,
            "number": number_count,
            "date": date_count,
            "empty": empty_count,
        })
    
    # Ищем границу: переход от текста к числам
    header_end = 1  # По умолчанию 1 строка
    
    for i in range(len(type_profiles) - 1):
        current = type_profiles[i]
        next_row = type_profiles[i + 1]
        
        # Текущая строка преимущественно текстовая
        current_is_text = current["text"] > current["number"]
        # Следующая строка преимущественно числовая
        next_is_numeric = next_row["number"] > next_row["text"]
        
        if current_is_text and next_is_numeric:
            header_end = i + 1
            break
    
    # Собираем header
    header_rows: list[dict[str, Any]] = []
    all_headers: list[str] = []
    
    for i in range(header_end):
        row_idx = region.top + i
        row_data = _collect_row_values(
            sheet, row_idx, region.left, region.right, merged_ranges_by_row
        )
        if row_data["text"]:
            header_rows.append(row_data)
            
            # Собираем отдельные значения
            for col_idx in range(region.left, region.right):
                cell = sheet.cell(row_idx + 1, col_idx + 1)
                
                # Разрешение merged cells
                cell_value = cell.value
                relevant_ranges = merged_ranges_by_row.get(row_idx + 1, []) if merged_ranges_by_row else []
                if cell_value is None and relevant_ranges:
                    for rng in relevant_ranges:
                        if rng.min_col <= (col_idx + 1) <= rng.max_col:
                            main_cell = sheet.cell(rng.min_row, rng.min_col)
                            cell_value = main_cell.value
                            break
                
                value = _normalize_cell_value(cell_value)
                if value:
                    all_headers.append(value)
    
    if not header_rows:
        return None
    
    return {
        "text": "\n".join(h["text"] for h in header_rows),
        "values": all_headers,
        "row_count": len(header_rows),
        "type_profiles": type_profiles[:header_end],
        "bbox_cells": {
            "l": region.left,
            "t": region.top,
            "r": region.right,
            "b": region.top + header_end,
        },
    }


def _detect_header_by_merged_cells(
    sheet: Worksheet,
    region: TableRegion,
    merged_ranges_by_row: dict[int, list] | None = None,
) -> dict[str, Any] | None:
    """
    Определяет header по наличию merged cells в верхних строках.
    
    Merged cells часто используются для многоуровневых заголовков.
    Header заканчивается на последней строке с merged cells.
    
    Примечание: не работает с ReadOnlyWorksheet (read_only=True).
    """
    # ReadOnlyWorksheet не имеет атрибута merged_cells
    if not hasattr(sheet, "merged_cells"):
        return None
    
    merged_in_header: list[dict[str, Any]] = []
    
    for merged_range in sheet.merged_cells.ranges:
        # Проверяем, попадает ли merged range в верхнюю часть таблицы (первые 3 строки)
        if (region.left <= merged_range.min_col - 1 < region.right and
            region.top <= merged_range.min_row - 1 < region.top + 3):
            
            merged_in_header.append({
                "min_row": merged_range.min_row - 1,
                "max_row": merged_range.max_row - 1,
                "min_col": merged_range.min_col - 1,
                "max_col": merged_range.max_col - 1,
                "value": sheet.cell(merged_range.min_row, merged_range.min_col).value,
            })
    
    if not merged_in_header:
        return None

    
    # Header заканчивается на последней merged cell
    max_merged_row = max(m["max_row"] for m in merged_in_header)
    header_rows_count = max_merged_row - region.top + 1
    
    # Собираем текст и значения header
    all_headers: list[str] = []
    header_texts: list[str] = []
    
    for row_idx in range(region.top, max_merged_row + 1):
        row_data = _collect_row_values(
            sheet, row_idx, region.left, region.right, merged_ranges_by_row
        )
        if row_data["text"]:
            header_texts.append(row_data["text"])
            
            # Собираем отдельные значения
            for col_idx in range(region.left, region.right):
                cell = sheet.cell(row_idx + 1, col_idx + 1)
                value = _normalize_cell_value(cell.value)
                if value:
                    all_headers.append(value)
    
    return {
        "text": "\n".join(header_texts),
        "values": all_headers,
        "row_count": header_rows_count,
        "has_merged_cells": True,
        "merged_areas": merged_in_header,
        "bbox_cells": {
            "l": region.left,
            "t": region.top,
            "r": region.right,
            "b": max_merged_row + 1,
        },
    }


def _store_header_metadata(
    context_index: dict[str, dict[str, Any]],
    table: TableItem,
    header_meta: dict[str, Any],
) -> None:
    """Регистрирует header таблицы во внешнем индексе."""
    table_key = _make_table_key(table)
    entry = context_index.setdefault(table_key, {})
    entry["header"] = header_meta


def _store_caption_metadata(
    context_index: dict[str, dict[str, Any]],
    table: TableItem,
    caption_meta: dict,
) -> None:
    """Регистрирует caption таблицы во внешнем индексе."""

    table_key = _make_table_key(table)
    entry = context_index.setdefault(table_key, {})
    entry["caption"] = caption_meta


def _make_table_key(table: TableItem) -> str:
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


def _ensure_table_meta(table: TableItem) -> FloatingMeta:
    """Гарантирует наличие FloatingMeta у таблицы и возвращает его."""

    meta = getattr(table, "meta", None)
    if meta is None:
        meta = FloatingMeta()
        table.meta = meta
    return meta
