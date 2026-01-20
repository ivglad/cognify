from __future__ import annotations

from fastapi import FastAPI, HTTPException
from loguru import logger

from app.schemas import ExecuteRequest, ExecuteResponse, HealthResponse
from app.executor import executor


app = FastAPI(
    title="Code Executor Service",
    description="Изолированное выполнение Python-кода в sandbox-контейнере",
    version="0.1.0",
)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Проверка состояния сервиса и подключения к Docker."""
    docker_status = "connected" if executor.is_docker_available() else "disconnected"
    return HealthResponse(status="ok", docker=docker_status)


@app.post("/execute", response_model=ExecuteResponse)
async def execute(request: ExecuteRequest) -> ExecuteResponse:
    """
    Выполняет Python-код в изолированном sandbox-контейнере.

    Код выполняется с ограничениями:
    - Без доступа к сети
    - Ограничение CPU/RAM/PID
    - Read-only файловая система
    - Таймаут выполнения

    Доступные библиотеки в sandbox: polars, numpy.
    Если указан data_path, данные загружаются в переменную `df`.
    """
    logger.info(
        f"Запрос на выполнение кода",
        code_length=len(request.code),
        data_path=request.data_path,
        timeout=request.timeout,
    )

    # Проверка доступности Docker
    if not executor.is_docker_available():
        raise HTTPException(
            status_code=503,
            detail="Docker недоступен",
        )

    # Выполнение кода
    result = executor.execute(
        code=request.code,
        data_path=request.data_path,
        timeout=request.timeout,
    )

    logger.info(
        f"Результат выполнения",
        success=result.success,
        execution_time_ms=result.execution_time_ms,
        output_length=len(result.output) if result.output else 0,
    )

    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8100)
