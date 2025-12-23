"""FastAPI приложение RAG API."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Request
from loguru import logger
from prometheus_fastapi_instrumentator import Instrumentator

from api.middleware import RequestContextMiddleware, S2SAuthMiddleware
from api.routes import create_router
from core.logging import setup_logging

setup_logging()


_RAG_ENV = os.getenv("RAG_ENV", "development").lower()
_IS_PRODUCTION = _RAG_ENV == "production"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Управляет жизненным циклом приложения.
    
    При старте прогревает все модели для исключения холодного старта.
    """
    from api.warmup import warmup_all

    logger.info("Прогрев моделей...")
    warmup_all()
    app.state.ready = True
    logger.info("API готов к работе")

    yield

    app.state.ready = False
    logger.info("API завершает работу")


def create_app() -> FastAPI:
    """Создаёт и настраивает FastAPI приложение."""
    app = FastAPI(
        title="Docwise RAG API",
        version="0.1.0",
        root_path="/api/rag",
        docs_url=None if _IS_PRODUCTION else "/docs",
        redoc_url=None if _IS_PRODUCTION else "/redoc",
        openapi_url=None if _IS_PRODUCTION else "/openapi.json",
        lifespan=lifespan,
    )

    # Liveness probe — процесс жив
    @app.get("/health", tags=["system"], summary="Liveness probe")
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    # Readiness probe — модели загружены, готов принимать трафик
    @app.get("/ready", tags=["system"], summary="Readiness probe")
    def readiness_check(request: Request) -> dict[str, str]:
        if not getattr(request.app.state, "ready", False):
            raise HTTPException(status_code=503, detail="Service not ready")
        return {"status": "ready"}

    # S2S аутентификация должна быть первой в цепочке (выполняется последней)
    app.add_middleware(S2SAuthMiddleware)
    app.add_middleware(RequestContextMiddleware)
    app.include_router(create_router())
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    return app


app = create_app()
