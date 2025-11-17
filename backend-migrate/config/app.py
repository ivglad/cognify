from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Основные настройки приложения"""

    APP_NAME: str = "backend-migrate"
    APP_ENV: str = "development"  # development, production, testing
    DEBUG: bool = True
    API_VERSION: str = "v1"

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8000"

    # JWT настройки
    SECRET_KEY: str = "your-secret-key-change-in-production-use-env-variable"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Список разрешённых CORS origins"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]


app_settings = AppSettings()
