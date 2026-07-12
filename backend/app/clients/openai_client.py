"""Single point of contact with the OpenAI SDK.

Every OpenAI call in the app (chat completions, embeddings) goes through this
client, so retry/backoff, timeout, and error-mapping behavior only needs to
be written once. Callers never touch the `openai` package directly.
"""
import asyncio

import openai
from openai import AsyncOpenAI

from app.config import Settings
from app.core.exceptions import (
    MissingAPIKeyError,
    NetworkError,
    OpenAIInvalidResponseError,
    OpenAIRateLimitError,
)
from app.logging_config import get_logger, log_with_fields
from app.utils.timing import measure_latency_ms

logger = get_logger(__name__)

_MAX_RETRIES = 3
_BASE_BACKOFF_SECONDS = 1.5


class OpenAIClient:
    def __init__(self, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise MissingAPIKeyError("OPENAI_API_KEY is not configured.")
        self._settings = settings
        self._client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=30.0)

    async def chat_completion(self, messages: list[dict[str, str]], temperature: float = 0.3) -> str:
        async def _call() -> str:
            response = await self._client.chat.completions.create(
                model=self._settings.openai_chat_model,
                messages=messages,  # type: ignore[arg-type]
                temperature=temperature,
            )
            if not response.choices or not response.choices[0].message.content:
                raise OpenAIInvalidResponseError("OpenAI returned an empty chat completion.")
            return response.choices[0].message.content

        with measure_latency_ms() as timing:
            result = await self._with_retries(_call, operation="chat_completion")
        log_with_fields(
            logger,
            20,
            "openai_chat_completion",
            model=self._settings.openai_chat_model,
            message_count=len(messages),
            latency_ms=timing["elapsed_ms"],
        )
        return result

    async def create_embeddings(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        async def _call() -> list[list[float]]:
            response = await self._client.embeddings.create(
                model=self._settings.openai_embedding_model,
                input=texts,
            )
            if len(response.data) != len(texts):
                raise OpenAIInvalidResponseError("OpenAI returned a mismatched number of embeddings.")
            return [item.embedding for item in response.data]

        with measure_latency_ms() as timing:
            result = await self._with_retries(_call, operation="create_embeddings")
        log_with_fields(
            logger,
            20,
            "openai_embeddings",
            model=self._settings.openai_embedding_model,
            input_count=len(texts),
            latency_ms=timing["elapsed_ms"],
        )
        return result

    async def _with_retries(self, call, *, operation: str):
        last_error: Exception | None = None
        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                return await call()
            except openai.RateLimitError as exc:
                last_error = exc
                log_with_fields(
                    logger, 30, "openai_rate_limited", operation=operation, attempt=attempt
                )
                if attempt < _MAX_RETRIES:
                    await asyncio.sleep(_BASE_BACKOFF_SECONDS * (2 ** (attempt - 1)))
                    continue
                raise OpenAIRateLimitError("OpenAI rate limit exceeded after retries.") from exc
            except openai.AuthenticationError as exc:
                raise MissingAPIKeyError("OpenAI rejected the configured API key.") from exc
            except (openai.APIConnectionError, openai.APITimeoutError) as exc:
                last_error = exc
                log_with_fields(
                    logger, 30, "openai_network_error", operation=operation, attempt=attempt
                )
                if attempt < _MAX_RETRIES:
                    await asyncio.sleep(_BASE_BACKOFF_SECONDS * (2 ** (attempt - 1)))
                    continue
                raise NetworkError("Could not reach OpenAI after retries.") from exc
            except openai.APIStatusError as exc:
                raise OpenAIInvalidResponseError(f"OpenAI returned status {exc.status_code}.") from exc

        # Unreachable in practice, but keeps type checkers happy.
        raise OpenAIInvalidResponseError(str(last_error) if last_error else "Unknown OpenAI error.")
