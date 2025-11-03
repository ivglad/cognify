from __future__ import annotations

from typing import Any, Iterable


def _first_float(obj: Any, candidates: Iterable[str]) -> float | None:
    """Извлекает первое числовое значение из объекта по списку имён атрибутов."""
    for attr in candidates:
        if hasattr(obj, attr):
            value = getattr(obj, attr)
            if value is None:
                continue
            try:
                return float(value)
            except (TypeError, ValueError):
                continue
    return None


def extract_page_size(size: Any) -> tuple[float, float] | None:
    """Возвращает размеры страницы (width, height) из объекта Docling.

    Ожидает объекты, у которых ширина/высота доступны под именами
    width/height или альтернативами (w/h, x/y). Возвращает None,
    если извлечь размеры нельзя или хотя бы одно из значений отсутствует.
    """
    if size is None:
        return None
    width = _first_float(size, ("width", "w", "x"))
    height = _first_float(size, ("height", "h", "y"))
    if width is None or height is None:
        return None
    return width, height
