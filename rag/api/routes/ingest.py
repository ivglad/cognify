from __future__ import annotations

import uuid
import json
from typing import Iterable

from fastapi import APIRouter, Depends, HTTPException, status

from rag.api import deps, schemas
from rag.api.services import jobs


router = APIRouter(prefix="/ingest", tags=["ingest"])


def _enqueue_documents(
    documents: Iterable[schemas.IngestDocument],
    settings: deps.AppSettings,
    redis_client,
) -> str:
    # TODO: подключить очередь (Redis Streams) для асинхронной обработки
    job_id = str(uuid.uuid4())
    jobs.create_job(job_id, status="queued")

    for document in documents:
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


@router.post("", response_model=schemas.IngestResponse, status_code=status.HTTP_202_ACCEPTED)
def ingest(
    request: schemas.IngestRequest,
    settings: deps.AppSettings = Depends(deps.get_settings),
    redis_client=Depends(deps.get_redis),
) -> schemas.IngestResponse:
    if not request.documents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Нет документов для обработки")

    job_id = _enqueue_documents(request.documents, settings, redis_client)
    return schemas.IngestResponse(job_id=job_id, status="queued")
