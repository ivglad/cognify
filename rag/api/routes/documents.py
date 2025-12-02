from __future__ import annotations

from typing import Annotated, List

from fastapi import APIRouter, Depends, Body, HTTPException, status

from api import deps, schemas
from utils.timing import timed


router = APIRouter(prefix="/documents", tags=["documents"])

Timings = Annotated[dict[str, float], Depends(deps.get_pipeline_timings)]


@router.delete("", status_code=status.HTTP_204_NO_CONTENT, summary="Удаление документов")
async def delete_documents(
    timings: Timings,
    tenant_id: str = Body(..., embed=True, example="default"),
    document_ids: List[str] | None = Body(None, embed=True),
    vector_db=Depends(deps.get_vector_db_adapter),
) -> None:
    """
    Удаляет документы из векторной базы данных.
    
    - Если передан **document_ids**, удаляются только указанные документы в рамках тенанта.
    - Если **document_ids** не передан или пуст, удаляются ВСЕ документы указанного тенанта.
    """
    if not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Необходимо указать tenant_id"
        )

    with timed(timings, "delete"):
        # vector_db.delete может быть синхронным или требовать выполнения в треде, 
        # но обычно операции удаления в клиентах БД достаточно быстры или асинхронны сами по себе.
        # Для безопасности и единообразия с search запустим в треде, если адаптер блокирующий.
        import asyncio
        await asyncio.to_thread(vector_db.delete, tenant_id, document_ids)
