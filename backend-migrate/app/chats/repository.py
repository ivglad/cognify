from sqlalchemy.orm import Session
from app.chats import models, schemas


def get_chat(db: Session, chat_id: int):
    return db.query(models.Chat).filter(models.Chat.id == chat_id).first()


def get_chats(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Chat).offset(skip).limit(limit).all()


def get_user_chats(db: Session, user_id: int):
    return db.query(models.Chat).filter(models.Chat.user_id == user_id).all()


def create_chat(db: Session, chat: schemas.ChatCreate):
    db_chat = models.Chat(**chat.model_dump())
    db.add(db_chat)
    db.commit()
    db.refresh(db_chat)
    return db_chat


def update_chat(db: Session, chat_id: int, chat: schemas.ChatUpdate):
    db_chat = get_chat(db, chat_id)
    if db_chat:
        update_data = chat.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_chat, key, value)
        db.commit()
        db.refresh(db_chat)
    return db_chat


def delete_chat(db: Session, chat_id: int):
    db_chat = get_chat(db, chat_id)
    if db_chat:
        db.delete(db_chat)
        db.commit()
    return db_chat
