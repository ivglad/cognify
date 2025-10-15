from __future__ import annotations

from typing import Sequence

from rag.api import schemas
from rag.workers.common import RetrievalResult


def prepare_plan(request: schemas.SearchRequest, default_limit: int) -> tuple[int, dict]:
    limit = request.limit or default_limit
    plan = request.plan.model_dump(exclude_none=True) if request.plan else {}
    if request.filters:
        plan.setdefault("filters", request.filters)
    return limit, plan


def normalize_query(normalizer, text: str, language: str | None) -> str:
    if not normalizer:
        return text
    return normalizer.normalize_text(text, language)


def ensure_dense_vector(plan: dict, embedding_provider, normalized_query: str) -> Sequence[float]:
    dense_plan = plan.setdefault("dense", {})
    if dense_plan.get("vector") is None:
        dense_vectors = embedding_provider.embed_query([normalized_query])
        if not dense_vectors:
            raise ValueError("Провайдер эмбеддингов вернул пустой результат")
        dense_plan["vector"] = dense_vectors[0]
    return dense_plan["vector"]


def ensure_sparse_vector(plan: dict, embedding_provider, normalized_query: str) -> dict[int, float] | None:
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


def serialize_results(results: Sequence[RetrievalResult]) -> list[schemas.SearchResultChunk]:
    payload: list[schemas.SearchResultChunk] = []
    for result in results:
        chunk = result.chunk
        payload.append(
            schemas.SearchResultChunk(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                tenant_id=chunk.tenant_id,
                text=chunk.text,
                modality=chunk.modality,
                metadata=dict(chunk.metadata),
                score=result.score,
            )
        )
    return payload


def build_search_response(results: Sequence[RetrievalResult]) -> schemas.SearchResponse:
    payload = serialize_results(results)
    return schemas.SearchResponse(results=payload, count=len(payload))


def execute_search(
    request: schemas.SearchRequest,
    default_limit: int,
    normalizer,
    embedding_provider,
    vector_db,
):
    limit, plan = prepare_plan(request, default_limit)
    normalized_query = normalize_query(normalizer, request.query, request.language)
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
