from __future__ import annotations

from importlib import import_module
from typing import Any, Mapping, Tuple

from rag.workers.common import Chunker, Converter

_PLUGIN_REGISTRY: Mapping[str, Mapping[str, str]] = {
    "converter": {
        "docling": "rag.plugins.convert_docling:DoclingConverterPlugin",
    },
    "chunker": {
        "docling": "rag.plugins.chunk_docling:DoclingHybridChunkerPlugin",
    },
}


def _split_entry(entry: Any) -> Tuple[str, Mapping[str, Any]]:
    if isinstance(entry, str):
        return entry, {}
    if isinstance(entry, Mapping):
        data = dict(entry)
        name = data.pop("name", None)
        if not name:
            raise ValueError("В секции плагина отсутствует поле name")
        return str(name), data
    raise TypeError("Некорректный формат секции плагина")


def _import_symbol(path: str):
    if ":" in path:
        module_name, symbol = path.split(":", 1)
    else:
        module_name, symbol = path.rsplit(".", 1)
    module = import_module(module_name)
    return getattr(module, symbol)


def _resolve_plugin(kind: str, name: str):
    registry = _PLUGIN_REGISTRY.get(kind, {})
    target = registry.get(name, name)
    return _import_symbol(target)


def load_converter(entry: Any) -> Converter:
    name, options = _split_entry(entry)
    converter_cls = _resolve_plugin("converter", name)
    return converter_cls(options)


def load_chunker(entry: Any) -> Chunker:
    name, options = _split_entry(entry)
    chunker_cls = _resolve_plugin("chunker", name)
    return chunker_cls(options)
