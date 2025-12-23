from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Конфигурация Yandex SpeechKit сервиса."""
    yandex_api_key: str
    yandex_folder_id: str
    # Per-tenant структура: /app/tenants/{tenant_id}/audio/
    tenants_dir: str = "/app/tenants"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
