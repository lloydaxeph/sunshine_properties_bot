#!/usr/bin/env python
"""Offline CLI: reads data/knowledge_base/**/*.md, chunks it, generates
embeddings, and upserts the results into Supabase.

Run manually whenever knowledge base content changes -- this is the
documented "re-index" step. Idempotent: re-running deletes and re-inserts
chunks per source file, so edited or removed sections don't leave stale rows
behind.

Usage:
    python scripts/index_knowledge_base.py [--dry-run] [--source-dir PATH]

    --dry-run   Chunk and count tokens only. Skips OpenAI embedding calls and
                all database writes. Use this to preview chunk boundaries and
                estimate cost before spending API credits.
"""
import argparse
import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.clients.openai_client import OpenAIClient  # noqa: E402
from app.clients.supabase_client import SupabaseClient  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.core.exceptions import AppError, InvalidDocumentError  # noqa: E402
from app.logging_config import configure_logging, get_logger  # noqa: E402
from app.rag.chunking import chunk_document  # noqa: E402
from app.rag.document_loader import discover_markdown_files, load_document  # noqa: E402
from app.services.embedding_service import EmbeddingService  # noqa: E402

logger = get_logger("index_knowledge_base")

# Rough cost estimate for text-embedding-3-small as of this writing.
_ESTIMATED_COST_PER_1K_TOKENS_USD = 0.00002


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--source-dir", type=str, default=None)
    args = parser.parse_args()

    configure_logging("INFO")
    settings = get_settings()

    source_dir = Path(args.source_dir) if args.source_dir else Path(settings.knowledge_base_dir)
    files = discover_markdown_files(source_dir)

    if not files:
        print(f"ERROR: no markdown files found under {source_dir}", file=sys.stderr)
        return 1

    print(f"Found {len(files)} knowledge base file(s) under {source_dir}\n")

    all_chunks = []
    error_count = 0
    for path in files:
        try:
            doc = load_document(path, source_dir)
            chunks = chunk_document(doc)
            all_chunks.extend(chunks)
            print(f"  {doc.source_path}: {len(chunks)} chunk(s)")
        except InvalidDocumentError as exc:
            error_count += 1
            print(f"  SKIPPED {path}: {exc}", file=sys.stderr)

    total_tokens = sum(c.token_count for c in all_chunks)
    est_cost = (total_tokens / 1000) * _ESTIMATED_COST_PER_1K_TOKENS_USD

    print(
        f"\nTotal: {len(all_chunks)} chunks, {total_tokens} tokens, "
        f"~${est_cost:.4f} estimated embedding cost, {error_count} file(s) skipped."
    )

    if args.dry_run:
        print("\nDry run complete. No embeddings generated, no database writes made.")
        return 0

    if not settings.openai_api_key:
        print("ERROR: OPENAI_API_KEY is not set.", file=sys.stderr)
        return 1
    if not settings.supabase_db_url:
        print("ERROR: SUPABASE_DB_URL is not set.", file=sys.stderr)
        return 1

    openai_client = OpenAIClient(settings)
    embedding_service = EmbeddingService(openai_client)
    supabase_client = SupabaseClient(settings)
    await supabase_client.connect()

    try:
        start = time.perf_counter()
        texts = [c.content for c in all_chunks]
        print(f"\nGenerating embeddings for {len(texts)} chunks...")
        embeddings = await embedding_service.embed_batch(texts)

        source_paths_processed: set[str] = set()
        for chunk in all_chunks:
            if chunk.source_path not in source_paths_processed:
                await supabase_client.delete_chunks_for_source(chunk.source_path)
                source_paths_processed.add(chunk.source_path)

        for chunk, embedding in zip(all_chunks, embeddings):
            await supabase_client.insert_chunk(
                source_path=chunk.source_path,
                category=chunk.category,
                title=chunk.title,
                section_heading=chunk.section_heading,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                token_count=chunk.token_count,
                embedding=embedding,
                metadata=chunk.metadata,
            )

        elapsed = time.perf_counter() - start
        final_count = await supabase_client.knowledge_base_count()
        print(
            f"\nIndexing complete in {elapsed:.1f}s. "
            f"{final_count} chunk(s) now stored in knowledge_base_documents."
        )
        return 0
    except AppError as exc:
        print(f"\nERROR: {exc.detail}", file=sys.stderr)
        return 1
    finally:
        await supabase_client.disconnect()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
