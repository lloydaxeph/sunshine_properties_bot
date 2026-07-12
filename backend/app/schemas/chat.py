from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=2000)


class RetrievedSourceOut(BaseModel):
    title: str
    similarity: float


class ChatResponse(BaseModel):
    reply: str
    conversation_id: str
    retrieved_sources: list[RetrievedSourceOut]
