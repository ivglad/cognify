from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

from rag.api import deps


@dataclass(slots=True)
class JobRecord:
    job_id: str
    status: str
    detail: Optional[str] = None


def _make_key(job_id: str) -> str:
    return f"job:{job_id}"


def create_job(job_id: str, status: str = "queued", detail: str | None = None) -> JobRecord:
    settings = deps.get_settings()
    client = deps.get_redis()
    record = JobRecord(job_id=job_id, status=status, detail=detail)
    payload = json.dumps({"status": status, "detail": detail}, ensure_ascii=False)
    client.set(_make_key(job_id), payload, ex=settings.redis_job_ttl_seconds)
    return record


def update_job(job_id: str, status: str, detail: str | None = None) -> None:
    settings = deps.get_settings()
    client = deps.get_redis()
    payload = json.dumps({"status": status, "detail": detail}, ensure_ascii=False)
    client.set(_make_key(job_id), payload, ex=settings.redis_job_ttl_seconds)


def get_job(job_id: str) -> Optional[JobRecord]:
    client = deps.get_redis()
    raw = client.get(_make_key(job_id))
    if raw is None:
        return None
    data = json.loads(raw)
    return JobRecord(job_id=job_id, status=str(data.get("status", "unknown")), detail=data.get("detail"))
