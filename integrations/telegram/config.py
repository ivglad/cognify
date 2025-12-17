from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Токен больше не обязателен — боты загружаются из API
    telegram_bot_token: Optional[str] = None
    backend_api_url: str = "http://nginx/api"
    speechkit_api_url: str = "http://localhost:8002/api/v1"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
