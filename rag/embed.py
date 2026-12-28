"""Turn text into vectors. Chunks and questions must use the same model."""

from openai import OpenAI

from rag.config import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL, require_env

# Keeps each request well under OpenAI's limit on total tokens per request.
BATCH_SIZE = 100


def embed_texts(texts):
    """Return one vector per text, in the same order."""
    client = OpenAI(api_key=require_env("OPENAI_API_KEY"), timeout=30)
    vectors = []
    for start in range(0, len(texts), BATCH_SIZE):
        response = client.embeddings.create(
            model=EMBEDDING_MODEL,
            dimensions=EMBEDDING_DIMENSIONS,
            input=texts[start : start + BATCH_SIZE],
        )
        vectors.extend(item.embedding for item in response.data)
    return vectors


def embed_text(text):
    return embed_texts([text])[0]
