"""
Модуль прогрева моделей API.

Загружает модели в память и выполняет пробные запросы
для исключения холодного старта на первом пользовательском запросе.
"""

from __future__ import annotations

from loguru import logger

from api.deps import get_embedding_provider, get_normalizer, get_reranker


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


def warmup_normalizer() -> None:
    """
    Прогревает текстовый нормализатор (spaCy).
    
    Загружает все spaCy-модели заранее, чтобы исключить холодный старт
    на первом запросе с лемматизацией.
    """
    logger.info("Прогрев нормализатора...")
    normalizer = get_normalizer()

    # Если нормализатор поддерживает явный warmup — вызываем его
    warmup_fn = getattr(normalizer, "warmup", None)
    if callable(warmup_fn):
        try:
            warmup_fn()
        except Exception as e:
            logger.warning("Не удалось прогреть нормализатор", error=str(e))
            return
    else:
        # Fallback: пробные вызовы нормализации для загрузки моделей
        try:
            normalizer.normalize_text("тестовый прогрев", language="ru")
            normalizer.normalize_text("warmup text", language="en")
        except Exception as e:
            logger.warning("Не удалось прогреть нормализатор (fallback)", error=str(e))
            return

    logger.info("Нормализатор прогрет")


def warmup_reranker() -> None:
    """
    Прогревает реранкер.
    
    Загружает модель BGE Reranker ONNX и выполняет пробный запрос.
    """
    logger.info("Прогрев реранкера...")
    reranker = get_reranker()

    # Пробный запрос для загрузки модели
    try:
        from core.types import Chunk, RetrievalResult
        
        dummy_chunk = Chunk(
            chunk_id="warmup",
            document_id="warmup",
            tenant_id="warmup",
            text="warmup document",
            modality="text",
            metadata={}
        )
        dummy_result = RetrievalResult(chunk=dummy_chunk, score=1.0)
        
        reranker.rerank("warmup query", [dummy_result], limit=1)
    except Exception as e:
        logger.warning("Не удалось прогреть реранкер", error=str(e))

    logger.info("Реранкер прогрет")


def warmup_all() -> None:
    """Прогревает все модели API перед обработкой запросов."""
    warmup_embedder()
    warmup_normalizer()
    warmup_reranker()
