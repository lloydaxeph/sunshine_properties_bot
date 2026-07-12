"""Assembles the final OpenAI message list from system prompt + retrieved
context + trimmed conversation history + the current user message.
"""
from app.prompts.system_prompt import SYSTEM_PROMPT
from app.services.retrieval_service import RetrievedChunk
from app.utils.tokens import count_tokens

_HISTORY_TOKEN_BUDGET = 3000


def format_context_block(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "CONTEXT:\n(No relevant information was found in the knowledge base for this question.)"

    lines = ["CONTEXT:"]
    for i, chunk in enumerate(chunks, start=1):
        heading = f" -- {chunk.section_heading}" if chunk.section_heading else ""
        lines.append(f"[{i}] (Source: {chunk.title}{heading})\n{chunk.content}")
    return "\n\n".join(lines)


def build_messages(
    retrieved_chunks: list[RetrievedChunk],
    history: list[dict[str, str]],
    user_message: str,
) -> list[dict[str, str]]:
    """`history` items are {"role": "user"|"assistant", "content": str}, oldest first."""
    system_content = SYSTEM_PROMPT + "\n\n" + format_context_block(retrieved_chunks)
    messages: list[dict[str, str]] = [{"role": "system", "content": system_content}]
    messages.extend(_trim_history(history))
    messages.append({"role": "user", "content": user_message})
    return messages


def _trim_history(history: list[dict[str, str]]) -> list[dict[str, str]]:
    """Keeps the most recent turns that fit within the history token budget."""
    trimmed: list[dict[str, str]] = []
    used_tokens = 0
    for turn in reversed(history):
        turn_tokens = count_tokens(turn["content"])
        if used_tokens + turn_tokens > _HISTORY_TOKEN_BUDGET:
            break
        trimmed.insert(0, turn)
        used_tokens += turn_tokens
    return trimmed
