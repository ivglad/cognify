from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    telegram_bot_token: str
    backend_api_url: str = "http://localhost:8001/api"
    speechkit_api_url: str = "http://localhost:8002/api/v1"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
