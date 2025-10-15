from __future__ import annotations

from fastapi import APIRouter, Depends

from rag.api import deps, schemas
from rag.api.services import search as search_service


router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=schemas.SearchResponse, summary="Гибридный поиск по индексам")
def search(
    request: schemas.SearchRequest,
    settings: deps.AppSettings = Depends(deps.get_settings),
    normalizer=Depends(deps.get_normalizer),
    embedding_provider=Depends(deps.get_embedding_provider),
    vector_db=Depends(deps.get_vector_db_adapter),
) -> schemas.SearchResponse:
    results, _normalized_query, _limit = search_service.execute_search(
        request=request,
        default_limit=settings.search_default_limit,
        normalizer=normalizer,
        embedding_provider=embedding_provider,
        vector_db=vector_db,
    )
    return search_service.build_search_response(results)
