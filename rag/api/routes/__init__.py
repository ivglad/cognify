from __future__ import annotations

from fastapi import APIRouter

from api.routes import answer, embed, ingest, jobs, search, upload


def create_router() -> APIRouter:
    """Создаёт и настраивает главный роутер API."""
    router = APIRouter()
    router.include_router(upload.router)
    router.include_router(ingest.router)
    router.include_router(jobs.router)
    router.include_router(search.router)
    router.include_router(answer.router)
    router.include_router(embed.router)
    return router
