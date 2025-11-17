from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship, object_session
from sqlalchemy.sql import func
from app.database import Base
from app.permissions.mixins import HasRoles


class User(Base, HasRoles):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=False)  # Хешированный пароль
    full_name = Column(String)
    phone = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Связь с чатами
    chats = relationship("Chat", back_populates="user")

    def _get_db_session(self):
        """Переопределяем метод для получения сессии БД из объекта"""
        return object_session(self)
