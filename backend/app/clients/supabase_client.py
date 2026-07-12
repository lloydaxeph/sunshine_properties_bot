"""Postgres connection pool + raw pgvector query helpers.

Uses asyncpg directly (no ORM) so the pgvector `<=>` cosine-distance query is
visible and teachable rather than hidden behind an abstraction layer.
"""
import json
from uuid import UUID

import asyncpg

from app.config import Settings
from app.core.exceptions import NetworkError
from app.logging_config import get_logger

logger = get_logger(__name__)


class SupabaseClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        try:
            self._pool = await asyncpg.create_pool(
                dsn=self._settings.supabase_db_url,
                min_size=1,
                max_size=5,
                command_timeout=15,
            )
        except (asyncpg.PostgresError, OSError) as exc:
            raise NetworkError("Could not connect to the database.") from exc

    async def disconnect(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    @property
    def pool(self) -> asyncpg.Pool:
        if self._pool is None:
            raise NetworkError("Database connection pool is not initialized.")
        return self._pool

    async def health_check(self) -> bool:
        try:
            async with self.pool.acquire() as conn:
                await conn.fetchval("select 1")
            return True
        except (asyncpg.PostgresError, OSError):
            return False

    # -- Knowledge base ------------------------------------------------

    async def knowledge_base_count(self) -> int:
        async with self.pool.acquire() as conn:
            return await conn.fetchval("select count(*) from knowledge_base_documents")

    async def delete_chunks_for_source(self, source_path: str) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                "delete from knowledge_base_documents where source_path = $1", source_path
            )

    async def insert_chunk(
        self,
        *,
        source_path: str,
        category: str,
        title: str,
        section_heading: str | None,
        chunk_index: int,
        content: str,
        token_count: int,
        embedding: list[float],
        metadata: dict,
    ) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                insert into knowledge_base_documents
                    (source_path, category, title, section_heading, chunk_index,
                     content, token_count, embedding, metadata)
                values ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                on conflict (source_path, chunk_index) do update set
                    category = excluded.category,
                    title = excluded.title,
                    section_heading = excluded.section_heading,
                    content = excluded.content,
                    token_count = excluded.token_count,
                    embedding = excluded.embedding,
                    metadata = excluded.metadata,
                    updated_at = now()
                """,
                source_path,
                category,
                title,
                section_heading,
                chunk_index,
                content,
                token_count,
                _embedding_to_pgvector(embedding),
                json.dumps(metadata),
            )

    async def similarity_search(
        self, query_embedding: list[float], top_k: int, category_filter: str | None = None
    ) -> list[dict]:
        vector_literal = _embedding_to_pgvector(query_embedding)
        if category_filter:
            rows = await self.pool.fetch(
                """
                select id, source_path, category, title, section_heading, content,
                       1 - (embedding <=> $1) as similarity
                from knowledge_base_documents
                where category = $3
                order by embedding <=> $1
                limit $2
                """,
                vector_literal,
                top_k,
                category_filter,
            )
        else:
            rows = await self.pool.fetch(
                """
                select id, source_path, category, title, section_heading, content,
                       1 - (embedding <=> $1) as similarity
                from knowledge_base_documents
                order by embedding <=> $1
                limit $2
                """,
                vector_literal,
                top_k,
            )
        return [dict(row) for row in rows]

    # -- Conversations ---------------------------------------------------

    async def get_or_create_conversation(self, session_id: str) -> UUID:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "select id from conversations where session_id = $1", session_id
            )
            if row:
                return row["id"]
            row = await conn.fetchrow(
                "insert into conversations (session_id) values ($1) returning id", session_id
            )
            return row["id"]

    async def get_conversation_by_session(self, session_id: str) -> UUID | None:
        row = await self.pool.fetchrow(
            "select id from conversations where session_id = $1", session_id
        )
        return row["id"] if row else None

    async def get_messages(self, conversation_id: UUID, limit: int) -> list[dict]:
        rows = await self.pool.fetch(
            """
            select role, content, created_at
            from messages
            where conversation_id = $1
            order by created_at asc
            limit $2
            """,
            conversation_id,
            limit,
        )
        return [dict(row) for row in rows]

    async def insert_message(
        self,
        *,
        conversation_id: UUID,
        role: str,
        content: str,
        retrieved_chunk_ids: list[UUID] | None = None,
    ) -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                insert into messages (conversation_id, role, content, retrieved_chunk_ids)
                values ($1, $2, $3, $4)
                """,
                conversation_id,
                role,
                content,
                retrieved_chunk_ids or [],
            )
            await conn.execute(
                "update conversations set updated_at = now() where id = $1", conversation_id
            )


def _embedding_to_pgvector(embedding: list[float]) -> str:
    """asyncpg has no native vector codec; pgvector accepts its text input format directly."""
    return "[" + ",".join(str(x) for x in embedding) + "]"
