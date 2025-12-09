from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    yandex_api_key: str
    yandex_folder_id: str
    audio_dir: str = "/app/audio"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
