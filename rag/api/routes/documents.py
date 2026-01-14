from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Annotated, List
from urllib.parse import unquote, urlparse

from fastapi import APIRouter, Body, Depends, HTTPException, status
from loguru import logger

from api import deps
from utils.timing import timed


router = APIRouter(prefix="/documents", tags=["documents"])

Timings = Annotated[dict[str, float], Depends(deps.get_pipeline_timings)]


def _extract_file_path(uri: str) -> Path | None:
    """Извлекает путь к файлу из URI."""
    if not uri:
        return None
    parsed = urlparse(uri)
    if parsed.scheme == "file":
        return Path(unquote(parsed.path))
    if parsed.scheme == "" and uri.startswith("/"):
        return Path(uri)
    return None


def _cleanup_redis_keys(
    redis_client,
    tenant_id: str,
    document_ids: List[str],
) -> list[str]:
    """Удаляет все ключи Redis для документов и возвращает список URI для удаления файлов.
    
    Структура ключей в Redis (создаются при ingest/upload):
    - dw:t:{tenant_id}:rag:hash:{document_id} -> content_hash (строка)
    - dw:t:{tenant_id}:rag:dedup:{content_hash} -> {document_id, job_id, uri} (JSON)
    
    Args:
        redis_client: Клиент Redis
        tenant_id: Идентификатор тенанта
        document_ids: Список ID документов для очистки
        
    Returns:
        Список URI файлов для последующего удаления с диска
    """
    uris: list[str] = []
    key_prefix = f"dw:t:{tenant_id}:rag"
    
    for doc_id in document_ids:
        # Получаем content_hash для поиска ключа дедупликации
        hash_key = f"{key_prefix}:hash:{doc_id}"
        content_hash = redis_client.get(hash_key)
        
        if content_hash:
            # Ключ dedup содержит URI файла для удаления
            dedup_key = f"{key_prefix}:dedup:{content_hash}"
            dedup_data = redis_client.get(dedup_key)
            
            if dedup_data:
                try:
                    data = json.loads(dedup_data)
                    uri = data.get("uri")
                    if uri and uri not in uris:
                        uris.append(uri)
                except Exception:
                    pass
                    
            # Удаляем ключ дедупликации
            redis_client.delete(dedup_key)
        
        # Удаляем маппинг document_id -> content_hash
        redis_client.delete(hash_key)
    
    return uris


def _cleanup_files(uris: list[str]) -> int:
    """Удаляет файлы по указанным URI. Возвращает количество удалённых файлов."""
    deleted = 0
    for uri in uris:
        path = _extract_file_path(uri)
        if path and path.exists() and path.is_file():
            try:
                path.unlink()
                deleted += 1
                logger.info(f"Удалён файл: {path}")
            except OSError as e:
                logger.warning(f"Не удалось удалить файл {path}: {e}")
    return deleted


@router.delete("", status_code=status.HTTP_204_NO_CONTENT, summary="Удаление документов")
async def delete_documents(
    timings: Timings,
    tenant_id: str = Body(..., embed=True, examples=["tenant_id"]),
    document_ids: List[str] | None = Body(None, embed=True),
    vector_db=Depends(deps.get_vector_db_adapter),
    redis_client=Depends(deps.get_redis),
) -> None:
    """
    Удаляет документы полностью: векторная БД, Redis ключи, файлы на диске.
    
    - Если передан **document_ids**, удаляются только указанные документы.
    - Если **document_ids** не передан, удаляются ВСЕ документы тенанта.
    """
    if not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Необходимо указать tenant_id"
        )

    with timed(timings, "delete"):
        await asyncio.to_thread(vector_db.delete, tenant_id, document_ids)
    
    if document_ids:
        with timed(timings, "cleanup_redis"):
            uris = await asyncio.to_thread(
                _cleanup_redis_keys, redis_client, tenant_id, document_ids
            )
        
        with timed(timings, "cleanup_files"):
            deleted_count = await asyncio.to_thread(_cleanup_files, uris)
            logger.info(f"Удалено файлов: {deleted_count} для tenant={tenant_id}")

