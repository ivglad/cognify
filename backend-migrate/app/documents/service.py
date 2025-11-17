import shutil
import uuid
from pathlib import Path
from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session
from app.documents import repository, schemas
from config.filesystems import filesystem_settings

# config/filesystems.py
UPLOAD_DIR = filesystem_settings.upload_path
ALLOWED_MIME_TYPES = filesystem_settings.allowed_mime_types_list
MAX_FILE_SIZE = filesystem_settings.MAX_FILE_SIZE


async def save_upload_file(upload_file: UploadFile) -> dict:
    """Сохранить загруженный файл на диск"""

    # Валидация типа файла
    if upload_file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400, detail=f"File type {upload_file.content_type} not allowed"
        )

    # Генерируем уникальное имя файла
    file_extension = Path(upload_file.filename).suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = UPLOAD_DIR / unique_filename

    # Сохраняем файл
    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(upload_file.file, buffer)
    finally:
        upload_file.file.close()

    # Получаем размер файла
    file_size = file_path.stat().st_size

    # Проверка размера
    if file_size > MAX_FILE_SIZE:
        file_path.unlink()  # Удаляем файл
        raise HTTPException(
            status_code=400,
            detail=f"File size exceeds maximum allowed size of {MAX_FILE_SIZE} bytes",
        )

    return {
        "filename": upload_file.filename,
        "filepath": str(file_path),
        "file_size": file_size,
        "mime_type": upload_file.content_type,
    }


def get_document(db: Session, document_id: int) -> schemas.Document:
    """Получить документ по ID"""
    db_document = repository.get_document(db, document_id)
    if db_document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return db_document


def get_documents(db: Session, skip: int = 0, limit: int = 100):
    """Получить список документов"""
    return repository.get_documents(db, skip=skip, limit=limit)


async def create_document(
    db: Session, title: str, file: UploadFile
) -> schemas.Document:
    """Создать новый документ с файлом"""

    # Сохраняем файл
    file_data = await save_upload_file(file)

    # Создаём запись в БД
    document_data = {"title": title, **file_data}

    return repository.create_document(db, document_data)


def update_document(
    db: Session, document_id: int, document: schemas.DocumentUpdate
) -> schemas.Document:
    """Обновить документ"""
    db_document = repository.update_document(db, document_id, document)
    if db_document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return db_document


def get_document_file_path(db: Session, document_id: int) -> tuple[Path, str, str]:
    """Получить путь к файлу документа для скачивания"""
    db_document = repository.get_document(db, document_id)
    if db_document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = Path(db_document.filepath)

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    return file_path, db_document.filename, db_document.mime_type


def delete_document(db: Session, document_id: int) -> schemas.Document:
    """Удалить документ и файл"""
    db_document = repository.get_document(db, document_id)
    if db_document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    # Удаляем файл с диска
    file_path = Path(db_document.filepath)
    if file_path.exists():
        file_path.unlink()

    # Удаляем запись из БД
    return repository.delete_document(db, document_id)
