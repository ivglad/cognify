from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Настройки базы данных"""

    DB_CONNECTION: str = "postgresql"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_DATABASE: str = "sqlalchemy_db"
    DB_USERNAME: str = "postgres"
    DB_PASSWORD: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def database_url(self) -> str:
        """Формирует DATABASE_URL из компонентов"""
        if self.DB_PASSWORD:
            return f"{self.DB_CONNECTION}://{self.DB_USERNAME}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_DATABASE}"
        else:
            return f"{self.DB_CONNECTION}://{self.DB_USERNAME}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_DATABASE}"


database_settings = DatabaseSettings()
