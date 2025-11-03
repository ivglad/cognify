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

    @app.on_event("startup")
    async def _warmup_models() -> None:
        """
        Warmup эмбеддингов в этом же процессе, чтобы исключить холодный старт.
        """
        from rag.api.deps import get_embedding_provider

        logger = logging.getLogger("uvicorn.error")
        try:
            import asyncio
            provider = get_embedding_provider()
            _ = await asyncio.to_thread(provider.embed_query, ["warmup"])  # type: ignore[arg-type]
            if hasattr(provider, "embed_sparse"):
                try:
                    await asyncio.to_thread(provider.embed_sparse, ["warmup"])  # type: ignore[attr-defined]
                except Exception:  # pragma: no cover
                    logger.warning({
                        "event": "разогрев_разреженный_пропущен",
                        "component": "embedding_provider",
                    })
            logger.info({"event": "разогрев_завершён", "component": "embedding_provider"})
        except Exception as exc:  # pragma: no cover
            logger.warning({"event": "разогрев_пропущен", "component": "embedding_provider", "error": repr(exc)})
    return app


app = create_app()
