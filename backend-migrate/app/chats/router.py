from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.chats import service, schemas
from app.database import get_db

router = APIRouter(prefix="/chats", tags=["chats"])


@router.post("/", response_model=schemas.Chat)
def create_chat(chat: schemas.ChatCreate, db: Session = Depends(get_db)):
    return service.create_chat(db, chat)


@router.get("/", response_model=List[schemas.Chat])
def read_chats(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return service.get_chats(db, skip=skip, limit=limit)


@router.get("/{chat_id}", response_model=schemas.Chat)
def read_chat(chat_id: int, db: Session = Depends(get_db)):
    return service.get_chat(db, chat_id)


@router.put("/{chat_id}", response_model=schemas.Chat)
def update_chat(chat_id: int, chat: schemas.ChatUpdate, db: Session = Depends(get_db)):
    return service.update_chat(db, chat_id, chat)


@router.delete("/{chat_id}", response_model=schemas.Chat)
def delete_chat(chat_id: int, db: Session = Depends(get_db)):
    return service.delete_chat(db, chat_id)


@router.get("/user/{user_id}", response_model=List[schemas.Chat])
def read_user_chats(user_id: int, db: Session = Depends(get_db)):
    return service.get_user_chats(db, user_id)
