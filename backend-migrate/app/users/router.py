from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.users import service, schemas
from app.users.models import User
from app.database import get_db
from app.auth.dependencies import get_current_active_user

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/", response_model=schemas.User)
def create_user(
    user: schemas.UserCreate,
    # current_user: User = Depends(get_current_active_user),  # Требует авторизацию
    db: Session = Depends(get_db)
):
    return service.create_user(db, user)


@router.get("/me", response_model=schemas.User)
def read_users_me(current_user: User = Depends(get_current_active_user)):
    """Получить текущего пользователя"""
    return current_user


@router.get("/", response_model=List[schemas.User])
def read_users(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),  # Требует авторизацию
    db: Session = Depends(get_db)
):
    return service.get_users(db, skip=skip, limit=limit)


@router.get("/{user_id}", response_model=schemas.User)
def read_user(
    user_id: int,
    current_user: User = Depends(get_current_active_user),  # Требует авторизацию
    db: Session = Depends(get_db)
):
    return service.get_user(db, user_id)


@router.put("/{user_id}", response_model=schemas.User)
def update_user(
    user_id: int,
    user: schemas.UserUpdate,
    current_user: User = Depends(get_current_active_user),  # Требует авторизацию
    db: Session = Depends(get_db)
):
    return service.update_user(db, user_id, user)


@router.delete("/{user_id}", response_model=schemas.User)
def delete_user(
    user_id: int,
    current_user: User = Depends(get_current_active_user),  # Требует авторизацию
    db: Session = Depends(get_db)
):
    return service.delete_user(db, user_id)
