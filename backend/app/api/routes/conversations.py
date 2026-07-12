from fastapi import APIRouter, Depends

from app.api.deps import get_conversation_service
from app.schemas.conversation import ConversationHistoryResponse, MessageOut
from app.services.conversation_service import ConversationService

router = APIRouter()


@router.get(
    "/conversations/{session_id}/messages", response_model=ConversationHistoryResponse
)
async def get_conversation_messages(
    session_id: str, conversation_service: ConversationService = Depends(get_conversation_service)
) -> ConversationHistoryResponse:
    rows = await conversation_service.get_history_for_response(session_id)
    if rows is None:
        return ConversationHistoryResponse(session_id=session_id, messages=[])
    return ConversationHistoryResponse(
        session_id=session_id,
        messages=[
            MessageOut(role=row["role"], content=row["content"], created_at=row["created_at"])
            for row in rows
        ],
    )
