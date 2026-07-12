"""Token counting/truncation helpers built on tiktoken.

Used both by the chunker (to keep chunks within a target token size) and by
the prompt builder (to trim conversation history so the final request stays
under the model's context window).
"""
import tiktoken

# gpt-4o-mini and text-embedding-3-small both use the o200k_base / cl100k_base
# family; cl100k_base is a close-enough approximation for chunk-sizing and
# history-trimming purposes (exact token accounting is done by the OpenAI API
# itself at request time -- this is a local estimate, not billing truth).
_ENCODING = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    if not text:
        return 0
    return len(_ENCODING.encode(text))


def truncate_to_token_limit(text: str, max_tokens: int) -> str:
    tokens = _ENCODING.encode(text)
    if len(tokens) <= max_tokens:
        return text
    return _ENCODING.decode(tokens[:max_tokens])
