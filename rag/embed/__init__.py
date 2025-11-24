from __future__ import annotations

from importlib import import_module
from typing import Any, Mapping, Tuple

from rag.core.interfaces import EmbeddingProvider

_PROVIDER_REGISTRY: Mapping[str, str] = {
    "sentence_transformers": "rag.embed.sentence_transformers:SentenceTransformersEmbeddingProvider",
    "tei": "rag.embed.tei:TEIEmbeddingProvider",
}


def _split_entry(entry: Any) -> Tuple[str, Mapping[str, Any]]:
    """Разделяет запись на имя и опции провайдера эмбеддингов."""
    if isinstance(entry, str):
        return entry, {}
    if isinstance(entry, Mapping):
        data = dict(entry)
        name = data.pop("name", None)
        if not name:
            raise ValueError("В секции embedding_provider отсутствует поле name")
        return str(name), data
    raise TypeError("Некорректный формат секции embedding_provider")


def _import_symbol(path: str):
    """Импортирует символ по пути module:symbol или module.symbol."""
    if ":" in path:
        module_name, symbol = path.split(":", 1)
    else:
        module_name, symbol = path.rsplit(".", 1)
    module = import_module(module_name)
    return getattr(module, symbol)


def load_embedding_provider(entry: Any) -> EmbeddingProvider:
    """Загружает провайдер эмбеддингов по имени или пути с опциями."""
    name, options = _split_entry(entry)
    target = _PROVIDER_REGISTRY.get(name, name)
    provider_cls = _import_symbol(target)
    return provider_cls(options)
