from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path
from urllib.parse import unquote, urlparse

from fastapi import APIRouter, Depends, HTTPException, status

from api import deps, schemas
from api.services import jobs


router = APIRouter(prefix="/ingest", tags=["ingest"])

_ALLOWED_BASE_PATHS = frozenset([
    "/app/uploads/tenants",
    "/app/uploads",
])
_CHUNK_SIZE = 8 * 1024 * 1024


def _validate_uri(uri: str) -> Path:
    """Валидирует URI и возвращает путь к файлу."""
    parsed = urlparse(uri)
    
    if parsed.scheme not in ("file", ""):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Неподдерживаемая схема URI: {parsed.scheme}. Ожидается file:// или путь"
        )
    
    path = Path(unquote(parsed.path)) if parsed.scheme == "file" else Path(uri)
    resolved = path.resolve()
    
    is_allowed = any(str(resolved).startswith(base) for base in _ALLOWED_BASE_PATHS)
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


def _compute_file_hash(path: Path) -> str:
    """Вычисляет SHA-256 хэш файла."""
    hasher = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(_CHUNK_SIZE):
            hasher.update(chunk)
    return hasher.hexdigest()


def _enqueue_document(
    document: schemas.IngestRequest,
    content_hash: str,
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
        "content_hash": content_hash,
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
    """Ставит документ в очередь на индексацию."""
    file_path = _validate_uri(request.uri)
    
    allowed_csv = settings.upload_allowed_types
    if allowed_csv:
        allowed_exts = {t.strip().lstrip('.').lower() for t in allowed_csv.split(',') if t.strip()}
        ext = file_path.suffix.lstrip('.').lower()
        if ext and ext not in allowed_exts:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Неразрешённое расширение: .{ext}"
            )
    
    content_hash = _compute_file_hash(file_path)
    
    # Ключи согласно multi-tenant плану: dw:t:<tenant_id>:...
    dedup_key = f"dw:t:{request.tenant_id}:rag:dedup:{content_hash}"
    existing = redis_client.get(dedup_key)
    
    if existing:
        try:
            ex = json.loads(existing)
            existing_job_id = ex.get("job_id")
            if existing_job_id:
                return schemas.IngestResponse(
                    job_id=str(existing_job_id),
                    document_id=str(ex.get("document_id") or request.document_id),
                    status="queued",
                )

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Документ уже загружен: content_hash={content_hash}, "
                    f"document_id={ex.get('document_id', 'unknown')}"
                ),
            )
        except json.JSONDecodeError:
            pass
    
    job_id = _enqueue_document(request, content_hash, settings, redis_client)
    ttl = int(settings.redis_job_ttl_seconds)
    
    mapping = {"document_id": request.document_id, "job_id": job_id, "uri": request.uri}
    redis_client.set(dedup_key, json.dumps(mapping, ensure_ascii=False), ex=ttl)
    
    hash_map_key = f"dw:t:{request.tenant_id}:rag:hash:{request.document_id}"
    redis_client.set(hash_map_key, content_hash, ex=ttl)
    
    return schemas.IngestResponse(
        job_id=job_id,
        document_id=request.document_id,
        status="queued",
    )

