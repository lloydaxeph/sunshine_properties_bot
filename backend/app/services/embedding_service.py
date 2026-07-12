"""Wraps OpenAI embedding calls with batching.

Used by both the offline indexing script (embedding many chunks at once) and
the retrieval service (embedding a single user query per chat turn).
"""
from app.clients.openai_client import OpenAIClient
from app.logging_config import get_logger, log_with_fields

logger = get_logger(__name__)

_BATCH_SIZE = 100


class EmbeddingService:
    def __init__(self, openai_client: OpenAIClient) -> None:
        self._openai_client = openai_client

    async def embed_query(self, text: str) -> list[float]:
        embeddings = await self._openai_client.create_embeddings([text])
        return embeddings[0]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        all_embeddings: list[list[float]] = []
        for start in range(0, len(texts), _BATCH_SIZE):
            batch = texts[start : start + _BATCH_SIZE]
            embeddings = await self._openai_client.create_embeddings(batch)
            all_embeddings.extend(embeddings)
            log_with_fields(
                logger,
                20,
                "embedding_batch_completed",
                batch_start=start,
                batch_size=len(batch),
            )
        return all_embeddings
