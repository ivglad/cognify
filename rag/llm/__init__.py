from __future__ import annotations

from importlib import import_module
from typing import Any, Mapping, Tuple

from core.interfaces import LLMProvider

_LLM_REGISTRY: Mapping[str, str] = {
    "yandex": "llm.yandex:YandexLLMProvider",
    "openai-proxy": "llm.openai_proxy:OpenAIProxyProvider",
}


def _split_entry(entry: Any) -> Tuple[str, Mapping[str, Any]]:
    """Разделяет запись на имя и опции провайдера LLM."""
    if isinstance(entry, str):
        return entry, {}
    if isinstance(entry, Mapping):
        data = dict(entry)
        name = data.pop("name", None)
        if not name:
            raise ValueError("В секции llm_provider отсутствует поле name")
        return str(name), data
    raise TypeError("Некорректный формат секции llm_provider")


def _import_symbol(path: str):
    """Импортирует символ по пути module:symbol или module.symbol."""
    if ":" in path:
        module_name, symbol = path.split(":", 1)
    else:
        module_name, symbol = path.rsplit(".", 1)
    module = import_module(module_name)
    return getattr(module, symbol)


def load_llm_provider(entry: Any) -> LLMProvider:
    """Загружает провайдер LLM по имени или пути с опциями."""
    name, options = _split_entry(entry)
    target = _LLM_REGISTRY.get(name, name)
    provider_cls = _import_symbol(target)
    return provider_cls(options)
