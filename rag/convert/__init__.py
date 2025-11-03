from __future__ import annotations

from importlib import import_module
from typing import Any, Mapping, Tuple

from rag.core.interfaces import Converter

_PLUGIN_REGISTRY: Mapping[str, str] = {
    "docling": "rag.convert.docling:DoclingConverterPlugin",
}


def _split_entry(entry: Any) -> Tuple[str, Mapping[str, Any]]:
    """Разделяет запись на имя и опции конвертера."""
    if isinstance(entry, str):
        return entry, {}
    if isinstance(entry, Mapping):
        data = dict(entry)
        name = data.pop("name", None)
        if not name:
            raise ValueError("В секции конвертера отсутствует поле name")
        return str(name), data
    raise TypeError("Некорректный формат секции конвертера")


def _import_symbol(path: str):
    """Импортирует символ по пути module:symbol или module.symbol."""
    if ":" in path:
        module_name, symbol = path.split(":", 1)
    else:
        module_name, symbol = path.rsplit(".", 1)
    module = import_module(module_name)
    return getattr(module, symbol)


def load_converter(entry: Any) -> Converter:
    """Загружает конвертер по имени или пути с опциями."""
    name, options = _split_entry(entry)
    target = _PLUGIN_REGISTRY.get(name, name)
    converter_cls = _import_symbol(target)
    return converter_cls(options)
