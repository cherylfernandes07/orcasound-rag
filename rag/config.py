"""Settings shared by the loader, notebook and API. Secrets come from .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = 1536  # must match the vector size in schema.sql

ANSWER_MODEL = "claude-sonnet-5-6"
# Dollars per million tokens for ANSWER_MODEL. Update these if the model or its price changes.
ANSWER_INPUT_PRICE = 2.00
ANSWER_OUTPUT_PRICE = 10.00
ANSWER_EFFORT = "medium"  # how much Claude thinks: low, medium, high, xhigh or max

# Metadata stores relative URLs such as /blog/...
SITE_URL = "https://www.orcasound.net"

load_dotenv(ROOT_DIR / ".env")


def require_env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is not set. Add it to .env (see .env.example).")
    return value
