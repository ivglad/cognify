from __future__ import annotations

from pydantic import BaseModel, Field


class ExecuteRequest(BaseModel):
    """Запрос на выполнение кода в sandbox."""

    code: str = Field(..., description="Python-код для выполнения")
    data_path: str | None = Field(
        default=None,
        description="Путь к Arrow/Pickle файлу с данными (опционально)",
    )
    timeout: int = Field(
        default=120,
        ge=1,
        le=300,
        description="Таймаут выполнения в секундах",
    )


class ExecuteResponse(BaseModel):
    """Ответ с результатом выполнения кода."""

    success: bool = Field(..., description="Успешность выполнения")
    output: str | None = Field(default=None, description="Stdout результат")
    error: str | None = Field(default=None, description="Сообщение об ошибке")
    execution_time_ms: int = Field(
        default=0,
        description="Время выполнения в миллисекундах",
    )


class HealthResponse(BaseModel):
    """Ответ проверки состояния сервиса."""

    status: str = "ok"
    docker: str = "connected"
