from __future__ import annotations

from typing import Sequence
import asyncio

from api import schemas
from core.types import RetrievalResult


from math import ceil

from api import deps

def _get_candidate_pool(reranker) -> int:
    """Возвращает размер пула кандидатов реранкера (если доступен)."""
    pool = getattr(reranker, "_candidate_pool", None)
    try:
        value = int(pool)
    except (TypeError, ValueError):
        return 0
    return value if value > 0 else 0


def _get_search_config() -> tuple[dict, dict]:
    """Возвращает конфигурацию search/answer из app.yaml с учётом значений по умолчанию."""
    app_config = deps.get_app_config()
    search_cfg = dict((app_config.get("search") or {}))
    answer_cfg = dict((app_config.get("answer") or {}))
    return search_cfg, answer_cfg


def resolve_limits_for_search(request: schemas.SearchRequest, settings, reranker) -> tuple[int, int]:
    """Возвращает (search_limit, retrieval_limit) для /search."""
    search_cfg, _ = _get_search_config()

    default_limit = int(search_cfg.get("default_limit", settings.search_default_limit))
    max_limit = int(search_cfg.get("max_limit", settings.search_max_limit))
    retrieval_factor = float(search_cfg.get("retrieval_factor", settings.search_retrieval_factor))

    search_limit_raw = request.limit or request.context_limit or default_limit
    search_limit = max(1, min(int(search_limit_raw), max_limit))

    factor_limit = ceil(search_limit * retrieval_factor)
    candidate_pool = _get_candidate_pool(reranker)

    retrieval_limit = max(search_limit, factor_limit, candidate_pool)
    # Не режем ниже candidate_pool, даже если max_limit меньше
    retrieval_ceiling = max(max_limit, candidate_pool)
    retrieval_limit = min(retrieval_limit, retrieval_ceiling)
    return search_limit, retrieval_limit


def resolve_limits_for_answer(
    request: schemas.SearchRequest,
    settings,
    reranker,
) -> tuple[int, int]:
    """Возвращает (search_limit, retrieval_limit) для /answer."""
    search_cfg, answer_cfg = _get_search_config()

    # Лимиты для /answer берём из соответствующей секции или настроек
    default_limit = int(answer_cfg.get("context_limit", settings.answer_context_limit))
    max_limit = int(search_cfg.get("max_limit", settings.search_max_limit))
    retrieval_factor = float(search_cfg.get("retrieval_factor", settings.search_retrieval_factor))

    # Приоритет: явный limit > context_limit из запроса
    search_limit_raw = request.limit or request.context_limit

    # Если лимиты чанков не указаны явно, пробуем вычислить на основе бюджета токенов (если это AnswerRequest)
    if not search_limit_raw:
        token_limit = getattr(request, "context_token_limit", None)
        # fallback на llm_options если основной параметр пуст
        if token_limit is None and hasattr(request, "llm_options") and request.llm_options:
            token_limit = request.llm_options.get("context_token_limit")
        
        if token_limit:
            # Эвристика: 1 чанк (512 токенов) + системные промпты и мета ~ 400 токенов "полезного" места на чанк
            search_limit_raw = ceil(int(token_limit) / 400)

    # Итоговый лимит с учётом fallback на default и ограничений сверху/снизу
    search_limit_raw = search_limit_raw or default_limit
    search_limit = max(1, min(int(search_limit_raw), max_limit))

    factor_limit = ceil(search_limit * retrieval_factor)
    candidate_pool = _get_candidate_pool(reranker)

    retrieval_limit = max(search_limit, factor_limit, candidate_pool)
    retrieval_ceiling = max(max_limit, candidate_pool)
    retrieval_limit = min(retrieval_limit, retrieval_ceiling)
    return search_limit, retrieval_limit


def prepare_plan(
    request: schemas.SearchRequest,
    retrieval_limit: int,
    vector_db_config: dict | None = None,
) -> tuple[int, dict]:
    """Готовит план поиска и определяет лимит результатов."""
    limit = retrieval_limit
    plan: dict = {}

    # Если передан список document_ids, добавляем его в план для фильтрации
    if request.document_ids:
        plan["document_ids"] = request.document_ids

    if isinstance(vector_db_config, dict):
        fusion_cfg = vector_db_config.get("fusion")
        if isinstance(fusion_cfg, dict):
            plan["fusion"] = dict(fusion_cfg)
        boosts_cfg = vector_db_config.get("boosts")
        if isinstance(boosts_cfg, list):
            plan["formula"] = {"boosts": [dict(item) for item in boosts_cfg]}

        # Пробрасываем веса векторов из конфига
        dense_weight = vector_db_config.get("dense_weight")
        if dense_weight is not None:
            plan.setdefault("dense", {})["weight"] = float(dense_weight)

        sparse_weight = vector_db_config.get("sparse_weight")
        if sparse_weight is not None:
            plan.setdefault("sparse", {})["weight"] = float(sparse_weight)

    return limit, plan


def normalize_query(normalizer, text: str) -> str:
    """Нормализует текст запроса с использованием нормализатора."""
    if not normalizer:
        return text
    return normalizer.normalize_text(text)


def ensure_dense_vector(plan: dict, embedding_provider, normalized_query: str) -> Sequence[float]:
    """Гарантирует наличие dense-вектора в плане поиска."""
    dense_plan = plan.setdefault("dense", {})
    if dense_plan.get("vector") is None:
        dense_vectors = embedding_provider.embed_query([normalized_query])
        if not dense_vectors:
            raise ValueError("Провайдер эмбеддингов вернул пустой результат")
        dense_plan["vector"] = dense_vectors[0]
    return dense_plan["vector"]


def ensure_sparse_vector(plan: dict, embedding_provider, normalized_query: str) -> dict[int, float] | None:
    """Гарантирует наличие sparse-вектора в плане поиска."""
    sparse_plan = plan.setdefault("sparse", {})
    if sparse_plan.get("vector") is not None:
        return sparse_plan["vector"]
    sparse_vectors = embedding_provider.embed_sparse([normalized_query])
    if not sparse_vectors:
        return None
    sparse_vector = sparse_vectors[0]
    if not sparse_vector:
        return None
    sparse_plan["vector"] = sparse_vector
    return sparse_vector


async def ensure_dense_vector_async(plan: dict, embedding_provider, normalized_query: str) -> Sequence[float]:
    """Асинхронно гарантирует наличие dense-вектора в плане поиска."""
    dense_plan = plan.setdefault("dense", {})
    if dense_plan.get("vector") is None:
        dense_vectors = await asyncio.to_thread(embedding_provider.embed_query, [normalized_query])
        if not dense_vectors:
            raise ValueError("Провайдер эмбеддингов вернул пустой результат")
        dense_plan["vector"] = dense_vectors[0]
    return dense_plan["vector"]


async def ensure_sparse_vector_async(plan: dict, embedding_provider, normalized_query: str) -> dict[int, float] | None:
    """Асинхронно гарантирует наличие sparse-вектора в плане поиска."""
    sparse_plan = plan.setdefault("sparse", {})
    if sparse_plan.get("vector") is not None:
        return sparse_plan["vector"]
    sparse_vectors = await asyncio.to_thread(embedding_provider.embed_sparse, [normalized_query])
    if not sparse_vectors:
        return None
    sparse_vector = sparse_vectors[0]
    if not sparse_vector:
        return None
    sparse_plan["vector"] = sparse_vector
    return sparse_vector


def serialize_results(results: Sequence[RetrievalResult]) -> list[schemas.SearchResultChunk]:
    """Сериализует результаты поиска в формат ответа API.
    
    Возвращает rerank_score если он был рассчитан реранкером,
    иначе исходный score из retrieval.
    """
    payload: list[schemas.SearchResultChunk] = []
    for result in results:
        chunk = result.chunk
        # Приоритет: rerank_score (после реранка) > score (из retrieval)
        final_score = result.rerank_score if result.rerank_score is not None else result.score
        payload.append(
            schemas.SearchResultChunk(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                tenant_id=chunk.tenant_id,
                text=chunk.text,
                modality=chunk.modality,
                metadata=dict(chunk.metadata),
                score=final_score,
            )
        )
    return payload


def build_search_response(results: Sequence[RetrievalResult]) -> schemas.SearchResponse:
    """Строит ответ поиска на основе результатов."""
    payload = serialize_results(results)
    return schemas.SearchResponse(results=payload, count=len(payload))


def execute_search(
    request: schemas.SearchRequest,
    retrieval_limit: int,
    normalizer,
    embedding_provider,
    vector_db,
    vector_db_config: dict | None = None,
):
    """Выполняет синхронный поиск по векторной базе данных."""
    limit, plan = prepare_plan(request, retrieval_limit, vector_db_config)
    normalized_query = normalize_query(normalizer, request.query)
    ensure_dense_vector(plan, embedding_provider, normalized_query)
    sparse_vector = ensure_sparse_vector(plan, embedding_provider, normalized_query)
    if sparse_vector is None:
        plan.pop("sparse", None)
    results = vector_db.hybrid_search(
        query=normalized_query,
        tenant_id=request.tenant_id,
        limit=limit,
        plan=plan,
    )
    return results, normalized_query, limit


async def execute_search_async(
    request: schemas.SearchRequest,
    retrieval_limit: int,
    normalizer,
    embedding_provider,
    vector_db,
    vector_db_config: dict | None = None,
):
    """Выполняет асинхронный поиск по векторной базе данных."""
    limit, plan = prepare_plan(request, retrieval_limit, vector_db_config)
    normalized_query = normalize_query(normalizer, request.query)
    await ensure_dense_vector_async(plan, embedding_provider, normalized_query)
    sparse_vector = await ensure_sparse_vector_async(plan, embedding_provider, normalized_query)
    if sparse_vector is None:
        plan.pop("sparse", None)
    results = await asyncio.to_thread(
        vector_db.hybrid_search,
        normalized_query,
        request.tenant_id,
        limit,
        plan,
    )

    return results, normalized_query, limit
