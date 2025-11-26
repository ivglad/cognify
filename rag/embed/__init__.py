"""Фабрика провайдеров эмбеддингов."""

from __future__ import annotations

from typing import Any, Mapping

from core.interfaces import EmbeddingProvider


def _parse_config(entry: Any) -> tuple[str, Mapping[str, Any]]:
    """
    Парсит конфигурацию провайдера эмбеддингов.

    Args:
        entry: Строка с именем или словарь с name и опциями

    Returns:
        Кортеж (имя провайдера, опции)
    """
    if isinstance(entry, str):
        return entry, {}

    if isinstance(entry, Mapping):
        data = dict(entry)
        name = data.pop("name", None)
        if not name:
            raise ValueError("В секции embedding_provider отсутствует поле 'name'")
        return str(name), data

    raise TypeError(f"Некорректный формат секции embedding_provider: {type(entry)}")


def load_embedding_provider(entry: Any) -> EmbeddingProvider:
    """
    Создаёт провайдер эмбеддингов по конфигурации.

    Поддерживаемые провайдеры:
    - bge_m3: Локальная модель BGE-M3 (для API)
    - http: HTTP-клиент к API эмбеддингов (для воркеров)

    Args:
        entry: Конфигурация провайдера

    Returns:
        Экземпляр EmbeddingProvider
    """
    name, options = _parse_config(entry)

    if name == "bge_m3":
        from embed.bge_m3 import BGEM3EmbeddingProvider
        return BGEM3EmbeddingProvider(options)

    if name == "http":
        from embed.http_client import EmbedHTTPClient
        return EmbedHTTPClient(options)

    raise ValueError(f"Неизвестный провайдер эмбеддингов: {name}")
