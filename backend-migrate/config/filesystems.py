from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class FilesystemSettings(BaseSettings):
    """Настройки файлового хранилища"""

    # Upload settings
    UPLOAD_DIR: str = "storage/documents"
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10 MB

    # Allowed MIME types
    ALLOWED_MIME_TYPES: str = "application/pdf,image/jpeg,image/png,image/gif,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain"

    # S3 settings
    S3_BUCKET: str = ""
    S3_REGION: str = "us-east-1"
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def allowed_mime_types_list(self) -> list[str]:
        """Список разрешённых MIME типов"""
        return [mime.strip() for mime in self.ALLOWED_MIME_TYPES.split(",")]

    @property
    def upload_path(self) -> Path:
        """Путь к папке загрузок"""
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path


filesystem_settings = FilesystemSettings()
