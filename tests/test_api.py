"""API tests. The answer step is replaced, so these are free and need no network."""

import anthropic
import httpx2
import openai
import psycopg
import pytest
from fastapi.testclient import TestClient

from api import main
from rag.llm import AnswerError

RESULT = {
    "question": "Who was Ruffles?",
    "found_answer": True,
    "answer": "Ruffles was J1 [1].",
    "sources": [
        {"number": 1, "title": "Echoes", "url": "https://example.com", "publishedAt": "2011-05-10"}
    ],
    "usage": {"model": "test", "input_tokens": 1, "output_tokens": 1, "cost": 0.01},
}


@pytest.fixture
def client(monkeypatch):
    for name in ("DATABASE_URL", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.setenv(name, "test")
    with TestClient(main.app) as client:
        yield client


def test_returns_answer_without_usage(client, monkeypatch):
    asked = []
    monkeypatch.setattr(main, "answer", lambda question: asked.append(question) or RESULT)
    response = client.post("/ask", json={"question": "  Who was Ruffles?  "})
    assert response.status_code == 200
    assert response.json() == {key: RESULT[key] for key in RESULT if key != "usage"}
    assert asked == ["Who was Ruffles?"]


@pytest.mark.parametrize("body", [{}, {"question": "   "}, {"question": "x" * 501}])
def test_rejects_bad_questions_without_answering(client, monkeypatch, body):
    monkeypatch.setattr(main, "answer", lambda question: pytest.fail("should not be called"))
    assert client.post("/ask", json=body).status_code == 422


REQUEST = httpx2.Request("POST", "https://example.com")


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (AnswerError("secret detail"), 502),
        (psycopg.OperationalError("secret detail"), 503),
        (anthropic.APIConnectionError(message="secret detail", request=REQUEST), 503),
        (openai.APIError("secret detail", request=REQUEST, body=None), 503),
    ],
)
def test_errors_are_clear_and_hide_details(client, monkeypatch, error, status):
    def fail(question):
        raise error

    monkeypatch.setattr(main, "answer", fail)
    response = client.post("/ask", json={"question": "Who was Ruffles?"})
    assert response.status_code == status
    assert "secret" not in response.text


def test_missing_setting_stops_startup(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"), TestClient(main.app):
        pass
