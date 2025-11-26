"""Маршруты API для получения эмбеддингов."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from api.deps import get_embedding_provider
from core.interfaces import EmbeddingProvider

router = APIRouter(tags=["embeddings"])


class EmbedRequest(BaseModel):
    """Запрос на создание эмбеддингов."""

    inputs: str | list[str] = Field(..., description="Текст или список текстов для эмбеддинга")
    mode: Literal["query", "document", "dense"] = Field(
        default="dense",
        description="Режим эмбеддинга: query для поисковых запросов, document для документов, dense для базового",
    )
    titles: list[str] | None = Field(
        default=None,
        description="Заголовки документов (только для mode=document)",
    )
    include_sparse: bool = Field(
        default=True,
        description="Включить sparse эмбеддинги в ответ",
    )


class EmbedResponse(BaseModel):
    """Ответ с эмбеддингами."""

    embeddings: list[list[float]] = Field(..., description="Dense эмбеддинги")
    sparse: list[dict[int, float]] | None = Field(
        default=None,
        description="Sparse эмбеддинги (лексические веса)",
    )

@router.post("/embed", summary="Создание эмбеддингов")
async def embed(
    payload: EmbedRequest,
    provider: EmbeddingProvider = Depends(get_embedding_provider),
) -> EmbedResponse:
    """
    Создаёт dense и sparse эмбеддинги для переданных текстов.

    Режимы:
    - `query`: для поисковых запросов
    - `document`: для документов (можно передать заголовки)
    - `dense`: базовый режим без специальной обработки
    """
    texts = [payload.inputs] if isinstance(payload.inputs, str) else payload.inputs

    if not texts:
        return EmbedResponse(embeddings=[], sparse=None)

    try:
        # Получаем dense эмбеддинги в зависимости от режима
        dense = _get_dense_embeddings(provider, texts, payload.mode, payload.titles)

        # Получаем sparse эмбеддинги если запрошены
        sparse = None
        if payload.include_sparse:
            sparse_result = provider.embed_sparse(texts)
            if sparse_result is not None:
                sparse = [dict(s) for s in sparse_result]

        return EmbedResponse(embeddings=dense, sparse=sparse)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _get_dense_embeddings(
    provider: EmbeddingProvider,
    texts: list[str],
    mode: str,
    titles: list[str] | None,
) -> list[list[float]]:
    """Получает dense эмбеддинги в зависимости от режима."""
    if mode == "query":
        return [list(v) for v in provider.embed_query(texts)]

    if mode == "document":
        return [list(v) for v in provider.embed_document(texts, titles)]

    # mode == "dense" или любой другой
    return [list(v) for v in provider.embed_dense(texts)]
