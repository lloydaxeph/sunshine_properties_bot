"""Orchestrates a single chat turn.

ChatService itself never talks to the database or OpenAI directly -- it only
calls ConversationService, RetrievalService, PromptBuilder, and
OpenAIClient, in that order. This is the concrete proof that no MCP layer is
needed: retrieval is just a normal async function call, not a separate
protocol hop.
"""
from dataclasses import dataclass
from uuid import UUID

from app.clients.openai_client import OpenAIClient
from app.core.exceptions import EmptyKnowledgeBaseError, TokenLimitExceededError
from app.logging_config import get_logger, log_with_fields
from app.prompts.prompt_builder import build_messages
from app.services.conversation_service import ConversationService
from app.services.retrieval_service import RetrievalService
from app.utils.timing import measure_latency_ms
from app.utils.tokens import count_tokens

logger = get_logger(__name__)

_MAX_USER_MESSAGE_TOKENS = 500


@dataclass(frozen=True)
class ChatResult:
    reply: str
    conversation_id: UUID
    retrieved_sources: list[dict]


class ChatService:
    def __init__(
        self,
        conversation_service: ConversationService,
        retrieval_service: RetrievalService,
        openai_client: OpenAIClient,
    ) -> None:
        self._conversation_service = conversation_service
        self._retrieval_service = retrieval_service
        self._openai_client = openai_client

    async def handle_message(self, session_id: str, user_message: str) -> ChatResult:
        if count_tokens(user_message) > _MAX_USER_MESSAGE_TOKENS:
            raise TokenLimitExceededError("Message exceeds the maximum allowed length.")

        conversation_id = await self._conversation_service.get_or_create(session_id)
        history = await self._conversation_service.get_history(conversation_id)

        try:
            retrieved_chunks = await self._retrieval_service.retrieve(user_message)
        except EmptyKnowledgeBaseError:
            retrieved_chunks = []
            reply = (
                "I couldn't find that information in our records yet. Our knowledge base may "
                "still be getting set up -- please reach out to sales@sunshineproperties.ph and "
                "our team will help you directly."
            )
            await self._conversation_service.save_turn(
                conversation_id,
                user_message=user_message,
                assistant_reply=reply,
                retrieved_chunk_ids=[],
            )
            return ChatResult(reply=reply, conversation_id=conversation_id, retrieved_sources=[])

        messages = build_messages(retrieved_chunks, history, user_message)

        with measure_latency_ms() as timing:
            reply = await self._openai_client.chat_completion(messages)

        retrieved_chunk_ids = [chunk.id for chunk in retrieved_chunks]
        await self._conversation_service.save_turn(
            conversation_id,
            user_message=user_message,
            assistant_reply=reply,
            retrieved_chunk_ids=retrieved_chunk_ids,
        )

        log_with_fields(
            logger,
            20,
            "chat_turn_completed",
            session_id=session_id,
            retrieved_chunk_count=len(retrieved_chunks),
            total_latency_ms=timing["elapsed_ms"],
        )

        return ChatResult(
            reply=reply,
            conversation_id=conversation_id,
            retrieved_sources=[
                {"title": chunk.title, "similarity": round(chunk.similarity, 3)}
                for chunk in retrieved_chunks
            ],
        )
