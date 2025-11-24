from __future__ import annotations

from fastapi import FastAPI
import logging
from prometheus_fastapi_instrumentator import Instrumentator

from rag.api.routes import create_router


def create_app() -> FastAPI:
    """Создаёт и настраивает FastAPI приложение."""
    app = FastAPI(
        title="Docwise RAG API",
        version="0.1.0",
        root_path="/api/rag",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    @app.get("/health", tags=["system"], summary="Проверка состояния сервиса")
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(create_router())
    # Метрики Prometheus
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    return app


app = create_app()
