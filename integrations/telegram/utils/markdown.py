"""Утилиты для работы с Telegram"""

import re


def escape_markdown(text: str) -> str:
    """
    Экранирует специальные символы Markdown для безопасной отправки в Telegram.
    Преобразует незакрытые/некорректные Markdown-конструкции в обычный текст.
    """
    if not text:
        return text

    # Удаляем Markdown-таблицы (заменяем на текст)
    text = _remove_markdown_tables(text)

    # Экранируем специальные символы, которые могут сломать парсинг
    # Telegram Markdown использует: * _ ` [ ]
    escape_chars = ['\\', '`']
    for char in escape_chars:
        text = text.replace(char, f'\\{char}')

    # Исправляем незакрытые звёздочки и подчёркивания
    text = _fix_unpaired_markers(text, '*')
    text = _fix_unpaired_markers(text, '_')

    return text


def _remove_markdown_tables(text: str) -> str:
    """Удаляет Markdown-таблицы, преобразуя их в простой текст"""
    lines = text.split('\n')
    result_lines = []
    in_table = False

    for line in lines:
        stripped = line.strip()

        # Определяем строку-разделитель таблицы (| --- | --- |)
        if re.match(r'^\|[\s\-:|]+\|$', stripped):
            in_table = True
            continue

        # Строка таблицы (начинается и заканчивается |)
        if stripped.startswith('|') and stripped.endswith('|'):
            # Преобразуем строку таблицы в обычный текст
            cells = [cell.strip() for cell in stripped.strip('|').split('|')]
            result_lines.append(' | '.join(cells))
            in_table = True
        else:
            in_table = False
            result_lines.append(line)

    return '\n'.join(result_lines)


def _fix_unpaired_markers(text: str, marker: str) -> str:
    """Исправляет незакрытые маркеры (*текст или _текст без пары)"""
    count = text.count(marker)

    # Если нечётное количество — экранируем все
    if count % 2 != 0:
        text = text.replace(marker, f'\\{marker}')

    return text
