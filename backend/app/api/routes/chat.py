from fastapi import APIRouter, Depends

from app.api.deps import get_chat_service
from app.schemas.chat import ChatRequest, ChatResponse, RetrievedSourceOut
from app.services.chat_service import ChatService

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def send_message(
    body: ChatRequest, chat_service: ChatService = Depends(get_chat_service)
) -> ChatResponse:
    result = await chat_service.handle_message(body.session_id, body.message)
    return ChatResponse(
        reply=result.reply,
        conversation_id=str(result.conversation_id),
        retrieved_sources=[RetrievedSourceOut(**s) for s in result.retrieved_sources],
    )
