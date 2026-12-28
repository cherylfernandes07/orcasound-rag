"""HTTP API for asking questions about Orcasound's posts.

Run with: uv run fastapi dev api/main.py

For local use only so far. Every question costs money, so add a limit per visitor
before making this public.
"""

import logging
from contextlib import asynccontextmanager
from typing import Annotated

import anthropic
import openai
import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints

from rag.config import require_env
from rag.llm import AnswerError, answer

MAX_QUESTION_CHARS = 500

logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app):
    # Stop at startup if a setting is missing, not on the first question.
    for name in ("DATABASE_URL", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        require_env(name)
    yield


app = FastAPI(title="Orcasound questions", lifespan=lifespan)


class AskRequest(BaseModel):
    question: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_QUESTION_CHARS),
    ]


class Source(BaseModel):
    number: int
    title: str
    url: str
    publishedAt: str


class AskResponse(BaseModel):
    question: str
    found_answer: bool
    answer: str
    sources: list[Source]


# A plain def, not async: FastAPI then runs it in a thread, so a slow answer
# doesn't block other requests.
@app.post("/ask")
def ask(request: AskRequest) -> AskResponse:
    try:
        result = answer(request.question)
    except AnswerError as error:
        logger.exception("Unusable reply from Claude")
        raise HTTPException(502, "Couldn't answer that question. Please try again.") from error
    except (anthropic.APIError, openai.APIError, psycopg.Error) as error:
        # Log the details, but don't show them to visitors.
        logger.exception("A service needed to answer is unavailable")
        raise HTTPException(
            503, "The question service is unavailable right now. Please try again later."
        ) from error
    logger.info("found_answer=%s cost=$%.4f", result["found_answer"], result["usage"]["cost"])
    return AskResponse.model_validate(result)
