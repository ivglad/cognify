from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

from api import deps


@dataclass(slots=True)
class JobRecord:
    """Запись о состоянии задачи в системе."""
    job_id: str
    status: str
    detail: Optional[str] = None


def _make_key(job_id: str) -> str:
    """Генерирует ключ Redis для хранения информации о задаче.
    
    Формат: dw:rag:job:<job_id> — job_id глобально уникален (UUID).
    """
    return f"dw:rag:job:{job_id}"


def create_job(job_id: str, status: str = "queued", detail: str | None = None) -> JobRecord:
    """Создаёт новую запись о задаче и сохраняет её в Redis."""
    settings = deps.get_settings()
    client = deps.get_redis()
    record = JobRecord(job_id=job_id, status=status, detail=detail)
    payload = json.dumps({"status": status, "detail": detail}, ensure_ascii=False)
    client.set(_make_key(job_id), payload, ex=settings.redis_job_ttl_seconds)
    return record


def update_job(job_id: str, status: str, detail: str | None = None) -> None:
    """Обновляет состояние существующей задачи в Redis."""
    settings = deps.get_settings()
    client = deps.get_redis()
    payload = json.dumps({"status": status, "detail": detail}, ensure_ascii=False)
    client.set(_make_key(job_id), payload, ex=settings.redis_job_ttl_seconds)


def get_job(job_id: str) -> Optional[JobRecord]:
    """Извлекает информацию о задаче из Redis и возвращает её."""
    client = deps.get_redis()
    raw = client.get(_make_key(job_id))
    if raw is None:
        return None
    data = json.loads(raw)
    return JobRecord(job_id=job_id, status=str(data.get("status", "unknown")), detail=data.get("detail"))
