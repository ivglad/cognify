from __future__ import annotations

from importlib import import_module
from typing import Any, Mapping, Tuple

from rag.core.interfaces import Reranker

_RERANKER_REGISTRY: Mapping[str, str] = {
    "passthrough": "rag.rerank.passthrough:PassthroughReranker",
    "bge_onnx": "rag.rerank.bge_onnx:BGEOnnxReranker",
}


def _split_entry(entry: Any) -> Tuple[str, Mapping[str, Any]]:
    """Разделяет запись на имя и опции реранкера."""
    if isinstance(entry, str):
        return entry, {}
    if isinstance(entry, Mapping):
        data = dict(entry)
        name = data.pop("name", None)
        if not name:
            raise ValueError("В секции reranker отсутствует поле name")
        return str(name), data
    raise TypeError("Некорректный формат секции reranker")


def _import_symbol(path: str):
    """Импортирует символ по пути module:symbol или module.symbol."""
    if ":" in path:
        module_name, symbol = path.split(":", 1)
    else:
        module_name, symbol = path.rsplit(".", 1)
    module = import_module(module_name)
    return getattr(module, symbol)


def load_reranker(entry: Any) -> Reranker:
    """Загружает реранкер по имени или пути с опциями."""
    name, options = _split_entry(entry)
    target = _RERANKER_REGISTRY.get(name, name)
    reranker_cls = _import_symbol(target)
    return reranker_cls(options)
