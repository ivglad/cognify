from __future__ import annotations

from importlib import import_module
from typing import Any, Mapping, Tuple

from rag.workers.common import EmbeddingProvider, LLMProvider, Normalizer, Reranker

_REGISTRY: Mapping[str, Mapping[str, str]] = {
    "embedding": {
        "sentence_transformers": "rag.providers.embeddings_sentence_transformers:SentenceTransformersEmbeddingProvider",
    },
    "normalizer": {
        "default": "rag.providers.normalizer_default:DefaultNormalizer",
    },
    "reranker": {
        "passthrough": "rag.providers.reranker_passthrough:PassthroughReranker",
    },
    "llm": {
        "stub": "rag.providers.llm_stub:StubLLMProvider",
        "yandex": "rag.providers.llm_yandex:YandexLLMProvider",
    },
}


def _split_entry(entry: Any) -> Tuple[str, Mapping[str, Any]]:
    if isinstance(entry, str):
        return entry, {}
    if isinstance(entry, Mapping):
        data = dict(entry)
        name = data.pop("name", None)
        if not name:
            raise ValueError("В секции провайдера отсутствует поле name")
        return str(name), data
    raise TypeError("Некорректный формат секции провайдера")


def _import_symbol(path: str):
    if ":" in path:
        module_name, symbol = path.split(":", 1)
    else:
        module_name, symbol = path.rsplit(".", 1)
    module = import_module(module_name)
    return getattr(module, symbol)


def _resolve(kind: str, name: str):
    registry = _REGISTRY.get(kind, {})
    target = registry.get(name, name)
    return _import_symbol(target)


def load_embedding_provider(entry: Any) -> EmbeddingProvider:
    name, options = _split_entry(entry)
    provider_cls = _resolve("embedding", name)
    return provider_cls(options)


def load_normalizer(entry: Any) -> Normalizer:
    name, options = _split_entry(entry)
    normalizer_cls = _resolve("normalizer", name)
    return normalizer_cls(options)


def load_reranker(entry: Any) -> Reranker:
    name, options = _split_entry(entry)
    reranker_cls = _resolve("reranker", name)
    return reranker_cls(options)


def load_llm_provider(entry: Any) -> LLMProvider:
    name, options = _split_entry(entry)
    llm_cls = _resolve("llm", name)
    return llm_cls(options)
