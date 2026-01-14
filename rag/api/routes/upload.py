from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile, status

from api import deps, schemas
from api.services import jobs


router = APIRouter(prefix="/upload", tags=["upload"])
CHUNK_SIZE_BYTES = 8 * 1024 * 1024


def _enqueue_document(
    document: schemas.IngestDocument,
    settings: deps.AppSettings,
    redis_client,
) -> str:
    """Добавляет документ в очередь обработки через Redis Stream."""
    job_id = str(uuid.uuid4())
    jobs.create_job(job_id, status="uploaded")
    message = {
        "job_id": job_id,
        "document_id": document.document_id,
        "tenant_id": document.tenant_id,
        "uri": document.uri,
        "content_hash": document.content_hash,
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


_FILENAME_SAFE_RE = re.compile(r"[^\w.\-]+", re.UNICODE)


def _sanitize_filename(name: str) -> str:
    """Очищает имя файла от небезопасных символов для хранения в файловой системе."""
    name = name.strip().replace(" ", "_")
    name = name.replace("/", "_").replace("\\", "_")
    name = _FILENAME_SAFE_RE.sub("_", name)
    return name or "file"


def _write_tmp_and_hash(file: UploadFile, settings: deps.AppSettings) -> tuple[Path, str, str]:
    """Записывает загруженный файл во временную директорию и вычисляет его SHA-256 хэш."""
    base_dir = Path(settings.uploads_dir)
    tmp_dir = base_dir / ".tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"{uuid.uuid4()}.part"

    hasher = hashlib.sha256()
    written = 0
    max_bytes = int(settings.upload_max_size_mb) * 1024 * 1024 if settings.upload_max_size_mb else None
    with tmp_path.open("wb") as out:
        while True:
            chunk = file.file.read(CHUNK_SIZE_BYTES)
            if not chunk:
                break
            out.write(chunk)
            hasher.update(chunk)
            written += len(chunk)
            if max_bytes and written > max_bytes:
                try:
                    tmp_path.unlink(missing_ok=True)
                finally:
                    raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Размер файла превышает допустимый")

    sha = hasher.hexdigest()
    sanitized = _sanitize_filename(file.filename or "file")
    return tmp_path, sha, sanitized


def _commit_tmp_to_final(tmp_path: Path, sha: str, sanitized: str, settings: deps.AppSettings) -> str:
    """Перемещает временный файл в постоянное хранилище с именем на основе хэша и расширения."""
    base_dir = Path(settings.uploads_dir)
    objects_dir = base_dir / "objects" / sha[:2] / sha[2:4]
    objects_dir.mkdir(parents=True, exist_ok=True)
    # Извлечь расширение из sanitized имени, если оно есть
    ext = Path(sanitized).suffix
    final_path = objects_dir / f"{sha}{ext}"
    if final_path.exists():
        tmp_path.unlink(missing_ok=True)
    else:
        os.replace(tmp_path, final_path)
    return f"file://{final_path.as_posix()}"


@router.post("", response_model=schemas.IngestUploadResponse, status_code=status.HTTP_202_ACCEPTED)
def upload_documents(
    tenant_id: str = Form(..., examples=["tenant_id"]),
    files: List[UploadFile] = File(...),
    metadata: str | None = Form(""),
    settings: deps.AppSettings = Depends(deps.get_settings),
    redis_client=Depends(deps.get_redis),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> schemas.IngestUploadResponse:
    """Загружает файлы документов, сохраняет их и ставит в очередь на обработку."""
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нет файлов для загрузки")

    allowed_csv = settings.upload_allowed_types
    allowed_exts = None
    if allowed_csv:
        allowed_exts = {t.strip().lstrip('.').lower() for t in allowed_csv.split(',') if t.strip()}

    if allowed_exts:
        for f in files:
            ext = Path(f.filename or '').suffix.lstrip('.').lower()
            if not ext or ext not in allowed_exts:
                raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=f"Неразрешённое расширение: .{ext if ext else '?'}")

    meta: dict = {}
    if metadata:
        try:
            meta = json.loads(metadata)
        except json.JSONDecodeError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Некорректный JSON в metadata")

    # Проверка идемпотентности запроса (ключ согласно multi-tenant плану)
    if idempotency_key:
        cache_key = f"dw:t:{tenant_id}:rag:idemp:{idempotency_key}"
        cached = redis_client.get(cache_key)
        if cached:
            data = json.loads(cached)
            return schemas.IngestUploadResponse(**data)

    batch_id = str(uuid.uuid4())
    results: list[schemas.DocumentUploadInfo] = []

    for f in files:
        tmp_path, sha, sanitized = _write_tmp_and_hash(f, settings)
        # Ключи согласно multi-tenant плану: dw:t:<tenant_id>:...
        dedup_key = f"dw:t:{tenant_id}:rag:dedup:{sha}"
        existing = redis_client.get(dedup_key)
        if existing:
            tmp_path.unlink(missing_ok=True)
            try:
                ex = json.loads(existing)
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Документ уже загружен: content_hash={sha}, document_id={ex.get('document_id', 'unknown')}"
                )
            except json.JSONDecodeError:
                pass

        document_id = str(uuid.uuid4())
        uri = _commit_tmp_to_final(tmp_path, sha, sanitized, settings)
        meta_f = dict(meta)
        meta_f["original_filename"] = f.filename or ""
        try:
            base = Path(f.filename or "").stem
        except Exception:  # noqa: BLE001
            base = ""
        if base:
            meta_f.setdefault("original_basename", base)
        doc = schemas.IngestDocument(
            document_id=document_id,
            tenant_id=tenant_id,
            uri=uri,
            content_hash=sha,
            metadata=meta_f,
        )
        job_id = _enqueue_document(doc, settings, redis_client)
        info = schemas.DocumentUploadInfo(
            document_id=document_id,
            job_id=job_id,
            tenant_id=tenant_id,
            content_hash=sha,
            uri=uri,
        )
        results.append(info)
        ttl = int(settings.redis_job_ttl_seconds)
        # Кэшируем для дедупликации
        mapping = {"document_id": document_id, "job_id": job_id, "uri": uri}
        redis_client.set(dedup_key, json.dumps(mapping, ensure_ascii=False), ex=ttl)
        # Маппинг document_id -> content_hash для очистки при удалении
        hash_map_key = f"dw:t:{tenant_id}:rag:hash:{document_id}"
        redis_client.set(hash_map_key, sha, ex=ttl)

    response = schemas.IngestUploadResponse(batch_id=batch_id, status="uploaded", documents=results)
    if idempotency_key:
        cache_key = f"dw:t:{tenant_id}:rag:idemp:{idempotency_key}"
        ttl = int(settings.redis_job_ttl_seconds)
        redis_client.set(cache_key, response.model_dump_json(), ex=ttl)
    return response
