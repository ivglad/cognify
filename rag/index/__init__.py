from __future__ import annotations

from importlib import import_module
from typing import Any, Mapping, Tuple

from rag.core.interfaces import VectorDBAdapter

_ADAPTER_REGISTRY: Mapping[str, str] = {
    "qdrant": "rag.index.qdrant:QdrantVectorDBAdapter",
    "infinity": "rag.index.infinity:InfinityVectorDBAdapter",
}


def _split_entry(entry: Any) -> Tuple[str, Mapping[str, Any]]:
    """Разделяет запись на имя и опции адаптера векторной базы данных."""
    if isinstance(entry, str):
        return entry, {}
    if isinstance(entry, Mapping):
        data = dict(entry)
        name = data.pop("name", None)
        if not name:
            raise ValueError("В секции vector_db отсутствует поле name")
        return str(name), data
    raise TypeError("Некорректный формат секции vector_db")


def _import_symbol(path: str):
    """Импортирует символ по пути module:symbol или module.symbol."""
    if ":" in path:
        module_name, symbol = path.split(":", 1)
    else:
        module_name, symbol = path.rsplit(".", 1)
    module = import_module(module_name)
    return getattr(module, symbol)


def load_vector_db_adapter(entry: Any) -> VectorDBAdapter:
    """Загружает адаптер векторной базы данных по имени или пути с опциями."""
    name, options = _split_entry(entry)
    target = _ADAPTER_REGISTRY.get(name, name)
    adapter_cls = _import_symbol(target)
    return adapter_cls(options)
