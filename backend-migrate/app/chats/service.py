from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.chats import repository, schemas
from app.users import repository as user_repository


def get_chat(db: Session, chat_id: int) -> schemas.Chat:
    """Получить чат по ID"""
    db_chat = repository.get_chat(db, chat_id)
    if db_chat is None:
        raise HTTPException(status_code=404, detail="Chat not found")
    return db_chat


def get_chats(db: Session, skip: int = 0, limit: int = 100) -> list[schemas.Chat]:
    """Получить список чатов"""
    return repository.get_chats(db, skip=skip, limit=limit)


def get_user_chats(db: Session, user_id: int) -> list[schemas.Chat]:
    """Получить все чаты пользователя"""
    # Проверяем существование пользователя
    db_user = user_repository.get_user(db, user_id)
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return repository.get_user_chats(db, user_id)


def create_chat(db: Session, chat: schemas.ChatCreate) -> schemas.Chat:
    """Создать новый чат"""
    # Проверяем существование пользователя
    db_user = user_repository.get_user(db, chat.user_id)
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return repository.create_chat(db, chat)


def update_chat(db: Session, chat_id: int, chat: schemas.ChatUpdate) -> schemas.Chat:
    """Обновить чат"""
    db_chat = repository.update_chat(db, chat_id=chat_id, chat=chat)
    if db_chat is None:
        raise HTTPException(status_code=404, detail="Chat not found")
    return db_chat


def delete_chat(db: Session, chat_id: int) -> schemas.Chat:
    """Удалить чат"""
    db_chat = repository.delete_chat(db, chat_id)
    if db_chat is None:
        raise HTTPException(status_code=404, detail="Chat not found")
    return db_chat
