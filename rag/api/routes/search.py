from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from api import deps, schemas
from api.services import search as search_service
from utils.timing import timed


router = APIRouter(prefix="/search", tags=["search"])

Timings = Annotated[dict[str, float], Depends(deps.get_pipeline_timings)]


@router.post("", response_model=schemas.SearchResponse, summary="Гибридный поиск по индексам")
async def search(
    request: schemas.SearchRequest,
    timings: Timings,
    settings: deps.AppSettings = Depends(deps.get_settings),
    normalizer=Depends(deps.get_normalizer),
    embedding_provider=Depends(deps.get_embedding_provider),
    vector_db=Depends(deps.get_vector_db_adapter),
    reranker=Depends(deps.get_reranker),
) -> schemas.SearchResponse:
    """Выполняет гибридный поиск документов с использованием векторов и переупорядочивания."""
    app_config = deps.get_app_config()
    vector_db_config = app_config.get("vector_db", {}) if isinstance(app_config, dict) else {}
    search_limit, retrieval_limit = search_service.resolve_limits_for_search(request, settings, reranker)

    with timed(timings, "search"):
        results, normalized_query, _limit = await search_service.execute_search_async(
            request=request,
            retrieval_limit=retrieval_limit,
            normalizer=normalizer,
            embedding_provider=embedding_provider,
            vector_db=vector_db,
            vector_db_config=vector_db_config,
        )

    with timed(timings, "rerank"):
        # reranker может быть синхронным — вынесем в отдельный поток, чтобы не блокировать event loop
        import asyncio
        reranked = await asyncio.to_thread(reranker.rerank, normalized_query, results, search_limit)
    return search_service.build_search_response(reranked)
