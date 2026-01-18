from __future__ import annotations

from functools import lru_cache
from time import perf_counter

import redis
from pydantic_settings import BaseSettings, SettingsConfigDict
from fastapi import Request
from loguru import logger

from config import get_config
from embed import load_embedding_provider
from index import load_vector_db_adapter
from normalize import load_normalizer
from rerank import load_reranker
from llm import load_llm_provider
from llm.router import LlmRouterProvider
from core.interfaces import (
    EmbeddingProvider,
    VectorDBAdapter,
    Normalizer,
    Reranker,
    LLMProvider,
)


class AppSettings(BaseSettings):
    """Настройки приложения RAG, извлекаемые из переменных окружения."""
    model_config = SettingsConfigDict(env_prefix="RAG_", env_file=".env", extra="allow")

    config_path: str | None = None
    search_default_limit: int = 10
    search_max_limit: int = 50
    search_retrieval_factor: float = 2.0
    answer_context_limit: int = 10
    redis_url: str = "redis://redis:6379/0"
    # Streams согласно multi-tenant плану: dw:streams:rag:<topic>
    redis_ingest_stream: str = "dw:streams:rag:ingest"
    redis_convert_stream: str = "dw:streams:rag:converted"
    redis_chunk_stream: str = "dw:streams:rag:chunked"
    redis_embed_stream: str = "dw:streams:rag:embedded"
    redis_dlq_stream: str = "dw:streams:rag:dlq"
    redis_stream_maxlen: int = 10_000
    redis_job_ttl_seconds: int = 7 * 24 * 3600
    redis_max_attempts: int = 3
    redis_retry_delay_seconds: float = 5.0
    log_level: str = "INFO"
    log_format: str = "text"  # json | text
    uploads_dir: str = "/app/uploads"
    upload_max_size_mb: int = 128
    upload_allowed_types: str | None = None


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """Возвращает кэшированный экземпляр настроек приложения."""
    return AppSettings()


@lru_cache(maxsize=1)
def get_app_config() -> dict:
    """Загружает конфигурацию из файла или возвращает значения по умолчанию."""
    settings = get_settings()
    return dict(get_config(settings.config_path))


@lru_cache(maxsize=1)
def get_embedding_provider() -> EmbeddingProvider:
    """Создаёт и кэширует провайдера эмбеддингов согласно конфигурации."""
    config = get_app_config()
    entry = config.get("embedding_provider", {"name": "bge_m3"})
    return load_embedding_provider(entry)


@lru_cache(maxsize=1)
def get_normalizer() -> Normalizer:
    """Возвращает нормализатор текста на основе конфигурации."""
    config = get_app_config()
    entry = config.get("normalizer", {"name": "default"})
    return load_normalizer(entry)


@lru_cache(maxsize=1)
def get_vector_db_adapter() -> VectorDBAdapter:
    """Инициализирует адаптер векторной БД и кэширует его.
    
    Если адаптер поддерживает normalizer, инъектирует его для извлечения ключевых слов.
    """
    config = get_app_config()
    entry = config.get("vector_db", {"name": "qdrant"})
    adapter = load_vector_db_adapter(entry)
    
    # Инъектируем normalizer если адаптер поддерживает его
    if hasattr(adapter, 'set_normalizer'):
        normalizer = get_normalizer()
        adapter.set_normalizer(normalizer)
        logger.debug(f"Normalizer инъектирован в {type(adapter).__name__}")
    
    return adapter


@lru_cache(maxsize=1)
def get_reranker() -> Reranker:
    """Возвращает компонент переупорядочивания результатов поиска."""
    config = get_app_config()
    entry = config.get("reranker", {"name": "passthrough"})
    return load_reranker(entry)


@lru_cache(maxsize=1)
def get_llm_provider() -> LLMProvider:
    """Создаёт провайдера LLM на основе окружения.
    
    Порядок приоритетов:
    1. Модели из llm_models (переданные из backend) - высший приоритет
    2. default_provider (Yandex и т.д.) - если llm_models пустой
    3. default_provider - fallback если модели из llm_models недоступны
    """
    proxy_provider = None
    try:
        proxy_provider = load_llm_provider({"name": "openai-proxy"})
    except Exception as exc:  # noqa: BLE001
        logger.warning("LLM прокси не настроен", error=str(exc))

    fallback_provider = load_llm_provider({
        "name": "yandex",
        "compat": "openai",
        "base_url": "https://llm.api.cloud.yandex.net/v1",
    })
    return LlmRouterProvider(proxy_provider=proxy_provider, default_provider=fallback_provider)


@lru_cache(maxsize=1)
def get_redis() -> redis.Redis:
    """Открывает соединение с Redis и кэширует его."""
    settings = get_settings()
    return redis.from_url(settings.redis_url, decode_responses=True)


def get_stream_settings() -> dict[str, str | int | float]:
    """Формирует словарь названий и параметров стримов для конвейера."""
    settings = get_settings()
    return {
        "ingest": settings.redis_ingest_stream,
        "converted": settings.redis_convert_stream,
        "chunked": settings.redis_chunk_stream,
        "embedded": settings.redis_embed_stream,
        "dlq": settings.redis_dlq_stream,
        "maxlen": settings.redis_stream_maxlen,
        "max_attempts": settings.redis_max_attempts,
        "retry_delay": settings.redis_retry_delay_seconds,
    }


async def get_pipeline_timings(request: Request):
    """Измеряет длительность обработки запроса и пишет агрегированную статистику."""
    timings: dict[str, float] = {}
    started_at = perf_counter()
    ok = True
    error_message: str | None = None
    try:
        yield timings
    except Exception as exc:
        ok = False
        error_message = repr(exc)
        raise
    finally:
        timings["total"] = perf_counter() - started_at
        # Логируем суммарную статистику по запросу в структурированном формате
        durations_sec = {}
        meta_info = {}
        for k, v in timings.items():
            if isinstance(v, (int, float)):
                durations_sec[k] = round(v, 3)
            else:
                meta_info[k] = v

        total_s = durations_sec.get("total")
        parts: list[str] = []
        if total_s is not None:
            parts.append(f"total={total_s} c")
        for key in ("search", "rerank", "llm"):
            value = durations_sec.get(key)
            if value is not None:
                parts.append(f"{key}={value} c")
        
        model = meta_info.get("_meta_model")
        provider = meta_info.get("_meta_provider")
        if model:
            parts.append(f"model={model}")
        if provider:
            parts.append(f"provider={provider}")

        summary = ", ".join(parts) if parts else "нет данных"
        logger.bind(path=request.url.path).info(
            f"Суммарные тайминги по запросу: {summary}",
            durations_sec=durations_sec,
            meta=meta_info,
            ok=ok,
            error=error_message,
        )
