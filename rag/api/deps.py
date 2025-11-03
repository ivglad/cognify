from __future__ import annotations

from functools import lru_cache
import logging
from time import perf_counter

import redis
from pydantic_settings import BaseSettings, SettingsConfigDict
from fastapi import Request

from rag.config import get_config
from rag.embed import load_embedding_provider
from rag.index import load_vector_db_adapter
from rag.normalize import load_normalizer
from rag.rerank import load_reranker
from rag.llm import load_llm_provider
from rag.core.interfaces import (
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
    answer_context_limit: int = 5
    redis_url: str = "redis://redis:6379/0"
    redis_ingest_stream: str = "ingest:documents"
    redis_convert_stream: str = "converted:documents"
    redis_chunk_stream: str = "chunked:documents"
    redis_embed_stream: str = "embedded:documents"
    redis_dlq_stream: str = "dlq:documents"
    redis_stream_maxlen: int = 10_000
    redis_job_ttl_seconds: int = 7 * 24 * 3600
    redis_max_attempts: int = 3
    redis_retry_delay_seconds: float = 5.0
    uploads_dir: str = "/app/uploads"
    upload_max_size_mb: int = 512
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
    entry = config.get("embedding_provider", {"name": "sentence_transformers"})
    return load_embedding_provider(entry)


@lru_cache(maxsize=1)
def get_normalizer() -> Normalizer:
    """Возвращает нормализатор текста на основе конфигурации."""
    config = get_app_config()
    entry = config.get("normalizer", {"name": "default"})
    return load_normalizer(entry)


@lru_cache(maxsize=1)
def get_vector_db_adapter() -> VectorDBAdapter:
    """Инициализирует адаптер векторной БД и кэширует его."""
    config = get_app_config()
    entry = config.get("vector_db", {"name": "qdrant"})
    return load_vector_db_adapter(entry)


@lru_cache(maxsize=1)
def get_reranker() -> Reranker:
    """Возвращает компонент переупорядочивания результатов поиска."""
    config = get_app_config()
    entry = config.get("reranker", {"name": "passthrough"})
    return load_reranker(entry)


@lru_cache(maxsize=1)
def get_llm_provider() -> LLMProvider:
    """Создаёт провайдера LLM согласно конфигурации приложения."""
    config = get_app_config()
    entry = config.get("llm_provider", {"name": "stub"})
    return load_llm_provider(entry)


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
    logger = logging.getLogger("uvicorn.error")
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
        logger.info({
            "event": "pipeline_summary",
            "durations_sec": {k: round(v, 3) for k, v in timings.items()},
            "ok": ok,
            "path": request.url.path,
        } | ({"error": error_message} if not ok else {}))
