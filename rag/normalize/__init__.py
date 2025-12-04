from __future__ import annotations

from importlib import import_module
from typing import Any, Mapping, Tuple

from core.interfaces import Normalizer

_NORMALIZER_REGISTRY: Mapping[str, str] = {
    "default": "normalize.default:DefaultNormalizer",
    "spacy": "normalize.spacy_normalizer:SpacyNormalizer",
}


def _split_entry(entry: Any) -> Tuple[str, Mapping[str, Any]]:
    """Разделяет запись на имя и опции нормализатора."""
    if isinstance(entry, str):
        return entry, {}
    if isinstance(entry, Mapping):
        data = dict(entry)
        name = data.pop("name", None)
        if not name:
            raise ValueError("В секции normalizer отсутствует поле name")
        # Опции могут быть вложены в ключ 'options' или на верхнем уровне
        options = data.get("options", data)
        return str(name), options
    raise TypeError("Некорректный формат секции normalizer")


def _import_symbol(path: str):
    """Импортирует символ по пути module:symbol или module.symbol."""
    if ":" in path:
        module_name, symbol = path.split(":", 1)
    else:
        module_name, symbol = path.rsplit(".", 1)
    module = import_module(module_name)
    return getattr(module, symbol)


def load_normalizer(entry: Any) -> Normalizer:
    """Загружает нормализатор по имени или пути с опциями."""
    name, options = _split_entry(entry)
    target = _NORMALIZER_REGISTRY.get(name, name)
    normalizer_cls = _import_symbol(target)
    return normalizer_cls(options)
