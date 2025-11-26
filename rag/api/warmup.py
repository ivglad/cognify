"""
Модуль прогрева моделей API.

Загружает модели в память и выполняет пробные запросы
для исключения холодного старта на первом пользовательском запросе.
"""

from __future__ import annotations

from loguru import logger

from api.deps import get_embedding_provider, get_reranker


def warmup_embedder() -> None:
    """
    Прогревает эмбеддер.
    
    Загружает модель BGE-M3 в VRAM и выполняет пробный запрос.
    """
    logger.info("Прогрев эмбеддера...")
    provider = get_embedding_provider()

    # Прогрев dense эмбеддингов
    provider.embed_query(["warmup"])

    # Прогрев sparse эмбеддингов
    try:
        provider.embed_sparse(["warmup"])
    except Exception as e:
        logger.warning("Не удалось прогреть sparse эмбеддинги", error=str(e))

    logger.info("Эмбеддер прогрет")


def warmup_reranker() -> None:
    """
    Прогревает реранкер.
    
    Загружает модель BGE Reranker ONNX и выполняет пробный запрос.
    """
    logger.info("Прогрев реранкера...")
    reranker = get_reranker()

    # Пробный запрос для загрузки модели
    try:
        reranker.rerank("warmup query", ["warmup document"])
    except Exception as e:
        logger.warning("Не удалось прогреть реранкер", error=str(e))

    logger.info("Реранкер прогрет")


def warmup_all() -> None:
    """Прогревает все модели API."""
    warmup_embedder()
    warmup_reranker()
