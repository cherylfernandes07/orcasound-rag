"""Embed data/chunks.json and replace the contents of the chunks table.

Run with: uv run python -m ingest.load
"""

import json

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg.types.json import Jsonb

from rag.config import DATA_DIR, ROOT_DIR, require_env
from rag.embed import embed_texts


def main():
    database_url = require_env("DATABASE_URL")
    chunks = json.loads((DATA_DIR / "chunks.json").read_text(encoding="utf-8"))
    if not chunks:
        raise SystemExit("data/chunks.json is empty; leaving the database unchanged.")

    # Embed before connecting, so a failure here never touches the database.
    print(f"Embedding {len(chunks)} chunks...")
    vectors = embed_texts([chunk["text"] for chunk in chunks])
    rows = [
        (
            chunk["id"],
            chunk["metadata"]["documentId"],
            chunk["text"],
            Jsonb(chunk["metadata"]),
            Vector(vector),
        )
        for chunk, vector in zip(chunks, vectors, strict=True)
    ]

    # One transaction: if anything fails, the old rows stay in place.
    with psycopg.connect(database_url) as conn:
        conn.execute((ROOT_DIR / "schema.sql").read_text(encoding="utf-8"))
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute("DELETE FROM chunks")
            cur.executemany(
                "INSERT INTO chunks (id, document_id, text, metadata, embedding)"
                " VALUES (%s, %s, %s, %s, %s)",
                rows,
            )
    print(f"Loaded {len(rows)} chunks into Neon.")


if __name__ == "__main__":
    main()
