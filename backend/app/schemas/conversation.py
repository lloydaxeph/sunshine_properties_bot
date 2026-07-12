from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class MessageOut(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime


class ConversationHistoryResponse(BaseModel):
    session_id: str
    messages: list[MessageOut]
