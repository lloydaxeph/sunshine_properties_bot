"""Query-time retrieval: embed the user's question, search pgvector, filter.

Runs on every user turn (not just the first message), since the topic of
conversation can shift mid-session.
"""
from dataclasses import dataclass
from uuid import UUID

from app.clients.supabase_client import SupabaseClient
from app.config import Settings
from app.core.exceptions import EmptyKnowledgeBaseError
from app.logging_config import get_logger, log_with_fields
from app.services.embedding_service import EmbeddingService
from app.utils.timing import measure_latency_ms

logger = get_logger(__name__)


@dataclass(frozen=True)
class RetrievedChunk:
    id: UUID
    source_path: str
    category: str
    title: str
    section_heading: str | None
    content: str
    similarity: float


class RetrievalService:
    def __init__(
        self,
        embedding_service: EmbeddingService,
        supabase_client: SupabaseClient,
        settings: Settings,
    ) -> None:
        self._embedding_service = embedding_service
        self._supabase_client = supabase_client
        self._settings = settings

    async def retrieve(
        self, query: str, top_k: int | None = None, category_filter: str | None = None
    ) -> list[RetrievedChunk]:
        top_k = top_k or self._settings.retrieval_top_k

        kb_count = await self._supabase_client.knowledge_base_count()
        if kb_count == 0:
            raise EmptyKnowledgeBaseError("The knowledge base has not been indexed yet.")

        query_embedding = await self._embedding_service.embed_query(query)

        with measure_latency_ms() as timing:
            rows = await self._supabase_client.similarity_search(
                query_embedding, top_k=top_k, category_filter=category_filter
            )

        threshold = self._settings.retrieval_similarity_threshold
        results = [
            RetrievedChunk(
                id=row["id"],
                source_path=row["source_path"],
                category=row["category"],
                title=row["title"],
                section_heading=row["section_heading"],
                content=row["content"],
                similarity=float(row["similarity"]),
            )
            for row in rows
            if float(row["similarity"]) >= threshold
        ]

        log_with_fields(
            logger,
            20,
            "retrieval_completed",
            query_length=len(query),
            top_k=top_k,
            candidates_returned=len(rows),
            above_threshold=len(results),
            latency_ms=timing["elapsed_ms"],
            similarity_scores=[round(r.similarity, 3) for r in results],
        )

        return results
