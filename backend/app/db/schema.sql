-- Sunshine Properties AI Chatbot -- Database Schema
-- Run this in the Supabase SQL editor (Project -> SQL Editor -> New query).
-- Safe to re-run: all statements are idempotent (IF NOT EXISTS / CREATE OR REPLACE).

-- ---------------------------------------------------------------------------
-- Extension: pgvector, provides the `vector` column type and similarity
-- operators (<->, <#>, <=>) used for embedding search.
-- ---------------------------------------------------------------------------
create extension if not exists vector;
create extension if not exists pgcrypto; -- gen_random_uuid()

-- ---------------------------------------------------------------------------
-- knowledge_base_documents
--
-- One row per chunk (not per source file). Each source markdown file under
-- data/knowledge_base/ is split into one or more chunks by the indexing
-- script (backend/scripts/index_knowledge_base.py); each chunk gets its own
-- embedding for independent retrieval.
-- ---------------------------------------------------------------------------
create table if not exists knowledge_base_documents (
    id              uuid primary key default gen_random_uuid(),
    source_path     text not null,              -- e.g. 'properties/property_001_horizon_heights_condo.md'
    category        text not null,              -- 'company' | 'properties' | 'process' | 'location_context' | 'legal' | 'faq'
    title           text not null,
    section_heading text,                       -- markdown heading this chunk was split under, if any
    chunk_index     integer not null,           -- 0-based order of this chunk within its source file
    content         text not null,
    token_count     integer not null,
    embedding       vector(1536) not null,      -- dimensionality of text-embedding-3-small
    metadata        jsonb not null default '{}'::jsonb,
    created_at      timestamptz not null default now(),
    updated_at      timestamptz not null default now(),
    unique (source_path, chunk_index)
);

create index if not exists idx_kb_documents_category
    on knowledge_base_documents (category);

create index if not exists idx_kb_documents_metadata
    on knowledge_base_documents using gin (metadata);

-- HNSW over IVFFlat: this knowledge base only has on the order of a few
-- hundred chunks. IVFFlat needs a meaningful number of rows for its
-- list-partitioning step to produce good recall and requires periodic
-- REINDEX as data grows; HNSW gives strong recall immediately with no
-- training/build step, at the cost of more memory per index entry -- an
-- acceptable tradeoff at this scale. See documentation/index.html for the
-- full explanation and the scale at which this decision should be revisited.
create index if not exists idx_kb_documents_embedding_hnsw
    on knowledge_base_documents
    using hnsw (embedding vector_cosine_ops)
    with (m = 16, ef_construction = 64);

-- ---------------------------------------------------------------------------
-- conversations
--
-- One row per browser session. session_id is a UUID generated client-side
-- (crypto.randomUUID()) and persisted in localStorage -- this is NOT
-- authentication, just a way to group messages into a conversation thread.
-- ---------------------------------------------------------------------------
create table if not exists conversations (
    id          uuid primary key default gen_random_uuid(),
    session_id  text not null unique,
    created_at  timestamptz not null default now(),
    updated_at  timestamptz not null default now()
);

create index if not exists idx_conversations_session_id
    on conversations (session_id);

-- ---------------------------------------------------------------------------
-- messages
--
-- One row per turn (user or assistant). retrieved_chunk_ids records which
-- knowledge_base_documents rows were used to ground an assistant reply, for
-- traceability/debugging -- it is NOT a foreign key array (a chunk can be
-- deleted/re-indexed without breaking historical message records).
-- ---------------------------------------------------------------------------
create table if not exists messages (
    id                   uuid primary key default gen_random_uuid(),
    conversation_id      uuid not null references conversations(id) on delete cascade,
    role                 text not null check (role in ('user', 'assistant')),
    content              text not null,
    retrieved_chunk_ids  uuid[] not null default '{}',
    created_at           timestamptz not null default now()
);

create index if not exists idx_messages_conversation_id
    on messages (conversation_id, created_at);
