from fastapi import APIRouter, Depends, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List

from app.documents import service, schemas
from app.database import get_db

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/", response_model=schemas.Document)
async def create_document(
    title: str = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)
):
    """Загрузить новый документ"""
    return await service.create_document(db, title, file)


@router.get("/", response_model=List[schemas.Document])
def read_documents(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Получить список документов"""
    return service.get_documents(db, skip=skip, limit=limit)


@router.get("/{document_id}", response_model=schemas.Document)
def read_document(document_id: int, db: Session = Depends(get_db)):
    """Получить информацию о документе"""
    return service.get_document(db, document_id)


@router.get("/{document_id}/download")
def download_document(document_id: int, db: Session = Depends(get_db)):
    """Скачать файл документа"""
    file_path, filename, media_type = service.get_document_file_path(db, document_id)
    return FileResponse(path=file_path, filename=filename, media_type=media_type)


@router.put("/{document_id}", response_model=schemas.Document)
def update_document(
    document_id: int, document: schemas.DocumentUpdate, db: Session = Depends(get_db)
):
    """Обновить информацию о документе"""
    return service.update_document(db, document_id, document)


@router.delete("/{document_id}", response_model=schemas.Document)
def delete_document(document_id: int, db: Session = Depends(get_db)):
    """Удалить документ"""
    return service.delete_document(db, document_id)
