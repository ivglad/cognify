from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.users import repository, schemas


def get_user(db: Session, user_id: int) -> schemas.User:
    """Получить пользователя по ID"""
    db_user = repository.get_user(db, user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return db_user


def get_users(db: Session, skip: int = 0, limit: int = 100) -> list[schemas.User]:
    """Получить список пользователей"""
    return repository.get_users(db, skip=skip, limit=limit)


def create_user(db: Session, user: schemas.UserCreate) -> schemas.User:
    """Создать нового пользователя"""
    # Проверка на существование email
    db_user = repository.get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Создание пользователя
    return repository.create_user(db, user)


def update_user(db: Session, user_id: int, user: schemas.UserUpdate) -> schemas.User:
    """Обновить пользователя"""
    db_user = repository.update_user(db, user_id=user_id, user=user)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return db_user


def delete_user(db: Session, user_id: int) -> schemas.User:
    """Удалить пользователя"""
    db_user = repository.delete_user(db, user_id)
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return db_user
