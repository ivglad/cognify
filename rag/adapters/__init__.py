from __future__ import annotations

from importlib import import_module
from typing import Any, Mapping, Tuple

from rag.workers.common import VectorDBAdapter

_REGISTRY: Mapping[str, str] = {
    "qdrant": "rag.adapters.vectordb_qdrant:QdrantVectorDBAdapter",
    "infinity": "rag.adapters.vectordb_infinity:InfinityVectorDBAdapter",
}


def _split_entry(entry: Any) -> Tuple[str, Mapping[str, Any]]:
    if isinstance(entry, str):
        return entry, {}
    if isinstance(entry, Mapping):
        data = dict(entry)
        name = data.pop("name", None)
        if not name:
            raise ValueError("В секции адаптера отсутствует поле name")
        return str(name), data
    raise TypeError("Некорректный формат секции адаптера")


def _import_symbol(path: str):
    if ":" in path:
        module_name, symbol = path.split(":", 1)
    else:
        module_name, symbol = path.rsplit(".", 1)
    module = import_module(module_name)
    return getattr(module, symbol)


def load_vector_db_adapter(entry: Any) -> VectorDBAdapter:
    name, options = _split_entry(entry)
    target = _REGISTRY.get(name, name)
    adapter_cls = _import_symbol(target)
    return adapter_cls(options)
