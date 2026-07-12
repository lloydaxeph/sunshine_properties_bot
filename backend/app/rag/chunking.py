"""Chunking strategy for RAG indexing.

1. Primary split: by `##` heading. Each section is a natural, semantically
   coherent unit (e.g. a property's "Payment Terms" section stays intact).
2. Fallback: any section exceeding MAX_CHUNK_TOKENS is further split with a
   fixed-size sliding window (with overlap) so no chunk overflows the model's
   effective context budget and no relevant sentence is orphaned at a
   boundary.
3. Tiny sections (below MIN_CHUNK_TOKENS) are merged into the next section
   rather than stored as their own near-empty chunk.
"""
import re
from dataclasses import dataclass

from app.rag.document_loader import LoadedDocument
from app.utils.tokens import count_tokens

MAX_CHUNK_TOKENS = 500
CHUNK_OVERLAP_TOKENS = 75
MIN_CHUNK_TOKENS = 40

_HEADING_RE = re.compile(r"^##\s+(.*)$", re.MULTILINE)


@dataclass(frozen=True)
class Chunk:
    source_path: str
    category: str
    title: str
    section_heading: str | None
    chunk_index: int
    content: str
    token_count: int
    metadata: dict


def chunk_document(doc: LoadedDocument) -> list[Chunk]:
    sections = _split_by_heading(doc.body)
    sections = _merge_small_sections(sections)

    chunks: list[Chunk] = []
    chunk_index = 0
    for heading, text in sections:
        for piece in _split_oversized(text):
            chunks.append(
                Chunk(
                    source_path=doc.source_path,
                    category=doc.category,
                    title=doc.title,
                    section_heading=heading,
                    chunk_index=chunk_index,
                    content=piece.strip(),
                    token_count=count_tokens(piece),
                    metadata=doc.metadata,
                )
            )
            chunk_index += 1
    return chunks


def _split_by_heading(body: str) -> list[tuple[str | None, str]]:
    matches = list(_HEADING_RE.finditer(body))
    if not matches:
        return [(None, body)]

    sections: list[tuple[str | None, str]] = []
    preamble = body[: matches[0].start()].strip()
    if preamble:
        sections.append((None, preamble))

    for i, match in enumerate(matches):
        heading = match.group(1).strip()
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        sections.append((heading, body[start:end].strip()))

    return sections


def _merge_small_sections(
    sections: list[tuple[str | None, str]],
) -> list[tuple[str | None, str]]:
    if not sections:
        return sections

    merged: list[tuple[str | None, str]] = []
    for heading, text in sections:
        if merged and count_tokens(text) < MIN_CHUNK_TOKENS:
            prev_heading, prev_text = merged[-1]
            merged[-1] = (prev_heading, prev_text + "\n\n" + text)
        else:
            merged.append((heading, text))
    return merged


def _split_oversized(text: str) -> list[str]:
    if count_tokens(text) <= MAX_CHUNK_TOKENS:
        return [text]

    words = text.split()
    pieces: list[str] = []
    current: list[str] = []
    current_tokens = 0

    for word in words:
        word_tokens = count_tokens(word + " ")
        if current_tokens + word_tokens > MAX_CHUNK_TOKENS and current:
            pieces.append(" ".join(current))
            overlap_words = _take_last_n_tokens_worth(current, CHUNK_OVERLAP_TOKENS)
            current = overlap_words[:]
            current_tokens = count_tokens(" ".join(current))
        current.append(word)
        current_tokens += word_tokens

    if current:
        pieces.append(" ".join(current))

    return pieces


def _take_last_n_tokens_worth(words: list[str], n_tokens: int) -> list[str]:
    tail: list[str] = []
    tokens_used = 0
    for word in reversed(words):
        word_tokens = count_tokens(word + " ")
        if tokens_used + word_tokens > n_tokens:
            break
        tail.insert(0, word)
        tokens_used += word_tokens
    return tail
