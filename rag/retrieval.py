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


def search(question, k=5):
    """Return the k closest chunks, best first."""
    vector = Vector(embed_text(question))
    with psycopg.connect(require_env("DATABASE_URL"), row_factory=dict_row) as conn:
        register_vector(conn)
        rows = conn.execute(SEARCH_SQL, {"vector": vector, "k": k}).fetchall()
    return [
        {
            "id": row["id"],
            "score": row["score"],
            "title": row["metadata"]["title"],
            "path": row["metadata"]["url"],
            "url": SITE_URL + row["metadata"]["url"],
            "text": row["text"],
            "metadata": row["metadata"],
        }
        for row in rows
    ]
