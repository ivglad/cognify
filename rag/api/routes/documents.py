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
from convert.docling.excel_artifact import delete_artifacts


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
) -> tuple[list[str], list[str]]:
    """Удаляет ключи Redis для документов и возвращает URI и job_id для очистки.
    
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
    job_ids: list[str] = []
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
                    job_id = data.get("job_id")
                    if job_id:
                        job_ids.append(str(job_id))
                except Exception:
                    pass
                    
            # Удаляем ключ дедупликации
            redis_client.delete(dedup_key)
        
        # Удаляем маппинг document_id -> content_hash
        redis_client.delete(hash_key)
    
    return uris, job_ids


def _mark_cancelled_jobs(
    redis_client,
    tenant_id: str,
    document_ids: List[str],
    job_ids: list[str],
    ttl_seconds: int,
) -> None:
    """Помечает задачи как отменённые и удаляет job-ключи в Redis."""
    for doc_id in document_ids:
        cancel_key = f"dw:t:{tenant_id}:rag:cancel:{doc_id}"
        redis_client.set(cancel_key, "1", ex=ttl_seconds)
        for stage in ("worker-convert", "worker-chunk", "worker-embed", "worker-index"):
            lock_key = f"dw:t:{tenant_id}:rag:lock:{stage}:{doc_id}"
            redis_client.delete(lock_key)
    for job_id in job_ids:
        redis_client.delete(f"dw:rag:job:{job_id}")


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
    settings: deps.AppSettings = Depends(deps.get_settings),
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
            uris, job_ids = await asyncio.to_thread(
                _cleanup_redis_keys, redis_client, tenant_id, document_ids
            )

        with timed(timings, "cancel_jobs"):
            await asyncio.to_thread(
                _mark_cancelled_jobs,
                redis_client,
                tenant_id,
                document_ids,
                job_ids,
                int(settings.redis_job_ttl_seconds),
            )
        
        with timed(timings, "cleanup_files"):
            deleted_count = await asyncio.to_thread(_cleanup_files, uris)
            logger.info(f"Удалено файлов: {deleted_count} для tenant={tenant_id}")

        with timed(timings, "cleanup_artifacts"):
            for doc_id in document_ids:
                await asyncio.to_thread(delete_artifacts, tenant_id, doc_id)
