from __future__ import annotations

from fastapi import APIRouter

from rag.api.routes import answer, jobs, search, upload


def create_router() -> APIRouter:
    """Создаёт и настраивает главный роутер API."""
    router = APIRouter()
    router.include_router(upload.router)
    router.include_router(jobs.router)
    router.include_router(search.router)
    router.include_router(answer.router)
    return router
