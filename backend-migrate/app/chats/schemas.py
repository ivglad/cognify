from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class ChatBase(BaseModel):
    messages: str
    user_id: int


class ChatCreate(ChatBase):
    pass


class ChatUpdate(BaseModel):
    messages: Optional[str] = None


class Chat(ChatBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
