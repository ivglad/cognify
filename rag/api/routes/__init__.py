from __future__ import annotations

from fastapi import APIRouter

from rag.api.routes import answer, ingest, jobs, search


def create_router() -> APIRouter:
    router = APIRouter()
    router.include_router(ingest.router)
    router.include_router(jobs.router)
    router.include_router(search.router)
    router.include_router(answer.router)
    return router
