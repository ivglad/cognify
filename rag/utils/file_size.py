"""Утилиты для работы с размерами файлов."""
from __future__ import annotations

from typing import Any


# Константы для конвертации
BYTES_IN_KB = 1024
BYTES_IN_MB = 1024 * 1024
BYTES_IN_GB = 1024 * 1024 * 1024


def mb_to_bytes(value: Any, default: int | None = None) -> int | None:
    """Конвертирует мегабайты в байты.

    Args:
        value: Значение в мегабайтах (число или строка)
        default: Значение по умолчанию, если конвертация невозможна

    Returns:
        Размер в байтах или default при ошибке
    """
    if value is None:
        return default
    try:
        return int(float(value) * BYTES_IN_MB)
    except (TypeError, ValueError):
        return default


def bytes_to_mb(value: Any, default: float | None = None) -> float | None:
    """Конвертирует байты в мегабайты.

    Args:
        value: Значение в байтах (число или строка)
        default: Значение по умолчанию, если конвертация невозможна

    Returns:
        Размер в мегабайтах или default при ошибке
    """
    if value is None:
        return default
    try:
        return float(value) / BYTES_IN_MB
    except (TypeError, ValueError):
        return default


def format_file_size(size_bytes: int) -> str:
    """Форматирует размер файла в человекочитаемый формат.

    Args:
        size_bytes: Размер в байтах

    Returns:
        Строка вида "1.5 MB", "256 KB", "2.1 GB"
    """
    if size_bytes >= BYTES_IN_GB:
        return f"{size_bytes / BYTES_IN_GB:.1f} GB"
    if size_bytes >= BYTES_IN_MB:
        return f"{size_bytes / BYTES_IN_MB:.1f} MB"
    if size_bytes >= BYTES_IN_KB:
        return f"{size_bytes / BYTES_IN_KB:.1f} KB"
    return f"{size_bytes} B"
