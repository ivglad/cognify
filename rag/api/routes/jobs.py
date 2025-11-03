from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from rag.api import schemas
from rag.api.services import jobs as job_service


router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("/{job_id}", response_model=schemas.JobStatusResponse)
def get_job_status(job_id: str) -> schemas.JobStatusResponse:
    """Возвращает текущий статус задачи по её идентификатору."""
    record = job_service.get_job(job_id)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена")
    return schemas.JobStatusResponse(job_id=record.job_id, status=record.status, detail=record.detail)


@router.post("/batch", response_model=schemas.JobsBatchResponse)
def get_jobs_batch(request: schemas.JobsBatchRequest) -> schemas.JobsBatchResponse:
    """Возвращает статусы для списка задач одним запросом."""
    statuses: list[schemas.JobStatusResponse] = []
    for jid in request.job_ids:
        record = job_service.get_job(jid)
        if record is None:
            statuses.append(schemas.JobStatusResponse(job_id=jid, status="not_found", detail=None))
        else:
            statuses.append(
                schemas.JobStatusResponse(job_id=record.job_id, status=record.status, detail=record.detail)
            )
    return schemas.JobsBatchResponse(statuses=statuses)
