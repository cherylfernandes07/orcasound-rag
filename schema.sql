-- Applied by ingest/load.py on every run, so each statement must be safe to repeat.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS chunks (
    id          text PRIMARY KEY,       -- documentId#chunkIndex
    document_id text NOT NULL,
    text        text NOT NULL,
    metadata    jsonb NOT NULL,
    embedding   vector(1536) NOT NULL   -- must match EMBEDDING_DIMENSIONS in rag/config.py
);
