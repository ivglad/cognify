from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from fastapi import APIRouter, Depends, HTTPException, status

from api import deps, schemas
from api.services import jobs


router = APIRouter(prefix="/ingest", tags=["ingest"])

# Разрешённые базовые пути для безопасности
_ALLOWED_BASE_PATHS = frozenset([
    "/app/uploads/documents",
    "/app/uploads",
])

def _validate_uri(uri: str) -> Path:
    """Валидирует URI и возвращает путь к файлу."""
    parsed = urlparse(uri)
    
    if parsed.scheme not in ("file", ""):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Неподдерживаемая схема URI: {parsed.scheme}. Ожидается file:// или путь"
        )
    
    if parsed.scheme == "file":
        path = Path(unquote(parsed.path))
    else:
        path = Path(uri)
    
    # Проверка безопасности: путь должен быть в разрешённой директории
    resolved = path.resolve()
    is_allowed = any(
        str(resolved).startswith(base) 
        for base in _ALLOWED_BASE_PATHS
    )
    
    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Путь к файлу вне разрешённых директорий"
        )
    
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Файл не найден: {uri}"
        )
    
    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Путь не является файлом: {uri}"
        )
    
    return path


def _enqueue_document(
    document: schemas.IngestRequest,
    settings: deps.AppSettings,
    redis_client,
) -> str:
    """Добавляет документ в очередь обработки через Redis Stream."""
    job_id = str(uuid.uuid4())
    jobs.create_job(job_id, status="queued")
    
    message = {
        "job_id": job_id,
        "document_id": document.document_id,
        "tenant_id": document.tenant_id,
        "uri": document.uri,
        "content_hash": document.content_hash or "",
        "metadata": json.dumps(document.metadata, ensure_ascii=False),
        "attempt": "0",
    }
    
    redis_client.xadd(
        settings.redis_ingest_stream,
        message,
        maxlen=settings.redis_stream_maxlen,
        approximate=True,
    )
    
    return job_id


@router.post("", response_model=schemas.IngestResponse, status_code=status.HTTP_202_ACCEPTED)
def ingest_document(
    request: schemas.IngestRequest,
    settings: deps.AppSettings = Depends(deps.get_settings),
    redis_client=Depends(deps.get_redis),
) -> schemas.IngestResponse:
    """Ставит документ в очередь на индексацию. Файл должен быть доступен по указанному URI."""
    # Валидация URI и проверка существования файла
    _validate_uri(request.uri)
    
    # Проверка расширения файла
    allowed_csv = settings.upload_allowed_types
    if allowed_csv:
        allowed_exts = {t.strip().lstrip('.').lower() for t in allowed_csv.split(',') if t.strip()}
        ext = Path(request.uri).suffix.lstrip('.').lower()
        if ext and ext not in allowed_exts:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Неразрешённое расширение: .{ext}"
            )
    
    # Создание задачи и постановка в очередь
    job_id = _enqueue_document(request, settings, redis_client)
    
    return schemas.IngestResponse(
        job_id=job_id,
        document_id=request.document_id,
        status="queued",
    )


@router.post("/batch", response_model=schemas.IngestBatchResponse, status_code=status.HTTP_202_ACCEPTED)
def ingest_batch(
    request: schemas.IngestBatchRequest,
    settings: deps.AppSettings = Depends(deps.get_settings),
    redis_client=Depends(deps.get_redis),
) -> schemas.IngestBatchResponse:
    """Ставит пакет документов в очередь на индексацию."""
    results: list[schemas.IngestResponse] = []
    errors: list[schemas.IngestError] = []
    
    for doc in request.documents:
        try:
            _validate_uri(doc.uri)
            job_id = _enqueue_document(doc, settings, redis_client)
            results.append(schemas.IngestResponse(
                job_id=job_id,
                document_id=doc.document_id,
                status="queued",
            ))
        except HTTPException as e:
            errors.append(schemas.IngestError(
                document_id=doc.document_id,
                error=e.detail,
            ))
    
    return schemas.IngestBatchResponse(
        documents=results,
        errors=errors,
    )
