from __future__ import annotations

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from api.routes import create_router
from api.middleware import RequestContextMiddleware
from core.logging import setup_logging


# Настраиваем логирование сразу при импорте модуля, чтобы перехватить логи Uvicorn
setup_logging()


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

    app.add_middleware(RequestContextMiddleware)
    app.include_router(create_router())
    # Метрики Prometheus
    Instrumentator().instrument(app).expose(app, endpoint="/metrics")

    return app


app = create_app()
