"""Детектор необходимости выполнения кода для аналитических запросов."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

from loguru import logger

from api.schemas import SearchResultChunk


# Паттерны запросов, требующих вычислений
CALCULATION_PATTERNS: tuple[re.Pattern[str], ...] = (
    # Агрегации
    re.compile(r"\b(посчитай|вычисли|рассчитай|подсчитай|сосчитай)\b", re.IGNORECASE),
    re.compile(r"\b(сумма|итого|всего|общ[ая|ее|ий])\b", re.IGNORECASE),
    re.compile(r"\b(среднее|средняя|средний|avg)\b", re.IGNORECASE),
    re.compile(r"\b(максимум|минимум|max|min)\b", re.IGNORECASE),
    # Группировка и сортировка
    re.compile(r"\b(сгруппируй|группировка|по группам)\b", re.IGNORECASE),
    re.compile(r"\b(отсортируй|сортировка|упорядочь)\b", re.IGNORECASE),
    re.compile(r"\b(отфильтруй|фильтр|выбери только)\b", re.IGNORECASE),
    # Топ/рейтинг
    re.compile(r"\b(топ[- ]?\d+|первые|последние)\b", re.IGNORECASE),
    re.compile(r"\b(больше|меньше|выше|ниже)\s+\d+", re.IGNORECASE),
    # Проценты и пропорции
    re.compile(r"\b(процент|доля|соотношение|пропорция)\b", re.IGNORECASE),
    # Сравнения
    re.compile(r"\b(сравни|сравнение|разница|отличие)\b", re.IGNORECASE),
    # Финансовые
    re.compile(r"\b(расходы?|доходы?|затраты|выручка|прибыль)\s+(за|в|на)\b", re.IGNORECASE),
    re.compile(r"\b(факт|план|бюджет)\b", re.IGNORECASE),
)

# Индикаторы табличных данных в контексте
TABLE_INDICATORS: tuple[str, ...] = (
    "|",           # Markdown таблицы
    "\t",          # Табуляция
    "┌", "─", "│", # Box drawing
    "Итого",
    "ИТОГО",
    "Всего",
)


@dataclass
class AnalysisIntent:
    """Результат анализа намерения запроса."""
    needs_code_execution: bool
    reason: str
    table_context_found: bool = False


def detect_calculation_intent(
    query: str,
    contexts: Sequence[SearchResultChunk],
) -> AnalysisIntent:
    """
    Определяет, требует ли запрос выполнения кода для расчётов.

    Args:
        query: Текст запроса пользователя.
        contexts: Найденные контексты из документов.

    Returns:
        AnalysisIntent с флагом необходимости выполнения кода.
    """
    # Проверяем наличие табличных данных в контексте
    table_context_found = False
    for ctx in contexts:
        text = ctx.text or ""
        if any(indicator in text for indicator in TABLE_INDICATORS):
            table_context_found = True
            break

    # Проверяем паттерны в запросе
    matched_patterns: list[str] = []
    query_lower = query.lower()

    for pattern in CALCULATION_PATTERNS:
        if pattern.search(query_lower):
            matched_patterns.append(pattern.pattern)

    if matched_patterns and table_context_found:
        logger.info(
            f"Обнаружен аналитический запрос",
            matched_patterns=len(matched_patterns),
            table_context=table_context_found,
        )
        return AnalysisIntent(
            needs_code_execution=True,
            reason=f"Найдены паттерны расчётов: {len(matched_patterns)}, табличные данные в контексте",
            table_context_found=True,
        )

    if matched_patterns:
        logger.debug(
            f"Найдены паттерны расчётов, но нет табличных данных",
            patterns=len(matched_patterns),
        )
        return AnalysisIntent(
            needs_code_execution=False,
            reason="Паттерны расчётов найдены, но табличные данные отсутствуют",
            table_context_found=False,
        )

    return AnalysisIntent(
        needs_code_execution=False,
        reason="Обычный текстовый запрос",
        table_context_found=table_context_found,
    )


def build_code_generation_prompt(
    query: str,
    table_context: str,
) -> str:
    """
    Создаёт промпт для генерации Python-кода LLM.

    Args:
        query: Запрос пользователя.
        table_context: Текст таблицы из контекста.

    Returns:
        Промпт для LLM.
    """
    return f"""Ты — аналитик данных. Напиши Python-код для ответа на вопрос пользователя.

ВАЖНО: Данные представлены в текстовом виде (markdown-таблицы), могут содержать лишние символы.
Тебе нужно:
1. Очистить текст и оставить только строки таблицы
2. Распарсить данные в DataFrame (используй polars)
3. Очистить числовые колонки от пробелов и нечисловых символов
4. Выполнить расчет и вывести ответ
5. Выведи также строки, которые использовались для расчета

ПРАВИЛА:
1. Используй polars (import polars as pl), numpy (import numpy as np), re, io.StringIO
2. Не надейся на заголовки — используй has_header=False и обращайся по индексам колонок (column_1, column_2...), если нужно
3. Числа (напр. '10 437,50') чисти так: .str.replace_all(r'[^\d,-]', '').str.replace(',', '.').cast(pl.Float64, strict=False)
4. Результат выведи через print()
5. Отвечай ТОЛЬКО кодом внутри блока ```python

ПРИМЕР КОДА (шаблон):
```python
import polars as pl
import numpy as np
import re
from io import StringIO

data = \"\"\"...\"\"\"

# 1. Парсинг
# Оставляем строки с разделителем |, убираем разделительные линии (|---|)
lines = [l.strip().strip('|') for l in data.split('\\n') if '|' in l and '---' not in l]
# Оставляем только строки с достаточным количеством колонок
lines = [l for l in lines if l.count('|') >= 2]
csv_data = '\\n'.join(lines)

# Читаем без хедеров
try:
    df = pl.read_csv(StringIO(csv_data), separator='|', has_header=False, truncate_ragged_lines=True, ignore_errors=True)
    # Удаляем пустые колонки
    df = df.select([c for c in df.columns if not c.startswith("_")])
except Exception as e:
    print(f"Ошибка парсинга: {{e}}")
    exit()

# 2. Очистка и поиск данных
# df = df.with_columns(pl.col('column_N').str.replace_all(r'[^\d,-]', '').str.replace(',', '.').cast(pl.Float64, strict=False))
# ...
```

ДАННЫЕ ИЗ ДОКУМЕНТА:
\"\"\"
{table_context[:4000]}
\"\"\"

ВОПРОС: {query}
"""

