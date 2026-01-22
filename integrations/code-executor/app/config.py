from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Конфигурация Code Executor сервиса."""

    # Путь к данным с артефактами
    data_dir: str = "/app/data"

    # Имя Docker volume для rag_data (обязательная переменная из .env)
    rag_data_volume: str

    # Таймаут выполнения кода (секунды)
    execution_timeout: int = 120

    # Лимиты ресурсов sandbox
    sandbox_memory_limit: str = "512m"
    sandbox_cpu_quota: int = 50000
    sandbox_pids_limit: int = 30

    # Имя Docker-образа sandbox
    sandbox_image: str = "docwise-sandbox:latest"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
