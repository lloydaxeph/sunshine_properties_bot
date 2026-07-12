"""Owns all reads/writes to the conversations and messages tables."""
from uuid import UUID

from app.clients.supabase_client import SupabaseClient
from app.config import Settings


class ConversationService:
    def __init__(self, supabase_client: SupabaseClient, settings: Settings) -> None:
        self._supabase_client = supabase_client
        self._settings = settings

    async def get_or_create(self, session_id: str) -> UUID:
        return await self._supabase_client.get_or_create_conversation(session_id)

    async def get_history(self, conversation_id: UUID) -> list[dict[str, str]]:
        rows = await self._supabase_client.get_messages(
            conversation_id, limit=self._settings.max_history_turns * 2
        )
        return [{"role": row["role"], "content": row["content"]} for row in rows]

    async def get_history_for_response(self, session_id: str) -> list[dict] | None:
        conversation_id = await self._supabase_client.get_conversation_by_session(session_id)
        if conversation_id is None:
            return None
        return await self._supabase_client.get_messages(
            conversation_id, limit=self._settings.max_history_turns * 2
        )

    async def save_turn(
        self,
        conversation_id: UUID,
        *,
        user_message: str,
        assistant_reply: str,
        retrieved_chunk_ids: list[UUID],
    ) -> None:
        await self._supabase_client.insert_message(
            conversation_id=conversation_id, role="user", content=user_message
        )
        await self._supabase_client.insert_message(
            conversation_id=conversation_id,
            role="assistant",
            content=assistant_reply,
            retrieved_chunk_ids=retrieved_chunk_ids,
        )
