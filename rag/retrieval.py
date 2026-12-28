"""Find the chunks closest in meaning to a question."""

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from rag.config import SITE_URL, require_env
from rag.embed import embed_text

# <=> is cosine distance, so 1 minus it is similarity: higher is closer.
SEARCH_SQL = """
    SELECT id, text, metadata, 1 - (embedding <=> %(vector)s) AS score
    FROM chunks
    ORDER BY embedding <=> %(vector)s
    LIMIT %(k)s
"""


# The rest of a page, given the chunks already found.
PAGE_SQL = """
    SELECT id, text, metadata, 1 - (embedding <=> %(vector)s) AS score
    FROM chunks
    WHERE document_id = %(document_id)s AND id <> ALL(%(found_ids)s)
    ORDER BY (metadata->>'chunkIndex')::int
"""


def connect():
    conn = psycopg.connect(
        require_env("DATABASE_URL"), row_factory=dict_row, connect_timeout=10
    )
    register_vector(conn)
    return conn


def to_result(row):
    return {
        "id": row["id"],
        "score": row["score"],
        "title": row["metadata"]["title"],
        "path": row["metadata"]["url"],
        "url": SITE_URL + row["metadata"]["url"],
        "text": row["text"],
        "metadata": row["metadata"],
    }


def search(question, k=5):
    """Return the k closest chunks, best first."""
    vector = Vector(embed_text(question))
    with connect() as conn:
        rows = conn.execute(SEARCH_SQL, {"vector": vector, "k": k}).fetchall()
    return [to_result(row) for row in rows]


def search_with_page(question, k=8, max_page_chunks=6):
    """Return the k closest chunks, plus the rest of the best-matching page if it is short.

    A post's conclusion often doesn't resemble the question, so search alone can miss it.
    """
    vector = Vector(embed_text(question))
    with connect() as conn:
        rows = conn.execute(SEARCH_SQL, {"vector": vector, "k": k}).fetchall()
        if rows and rows[0]["metadata"]["chunkCount"] <= max_page_chunks:
            rows += conn.execute(
                PAGE_SQL,
                {
                    "vector": vector,
                    "document_id": rows[0]["metadata"]["documentId"],
                    "found_ids": [row["id"] for row in rows],
                },
            ).fetchall()
    return [to_result(row) for row in rows]
