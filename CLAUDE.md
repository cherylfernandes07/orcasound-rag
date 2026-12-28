# orcasound-rag

Question answering (RAG) over Orcasound's published blog posts and projects. The content comes from the Sanity dataset behind the Orcasound site, whose code is in a separate repo, `orcahome`. Keep RAG files out of `orcahome`.

## Current state (2026-12-28)

Done:
- `ingest/extract.groq`: Sanity query for published blog posts and projects.
- `rag/chunk.py`: turns `data/chunks-input.json` into `data/chunks.json` (111 documents, 266 chunks, largest 3,854 characters). Ported from a JavaScript version, with identical output.
- `schema.sql`, `rag/config.py`, `rag/embed.py`, `ingest/load.py`: embed the chunks and load them into Neon (266 rows loaded).
- `rag/retrieval.py`, `rag/evaluate.py`, `eval/questions.json`, `notebooks/explore.ipynb`: search and test it. The expected page is in the top 5 for 18 of 19 questions; the miss ("How does ship noise affect orcas?") returns other pages that do answer it.
- `rag/llm.py`: `answer(question)`, using `search_with_page()`: the top 8 chunks, plus the rest of the best page if it has 6 chunks or fewer. On 2026-12-28 `--answers` gave 24/24 answered or declined as expected, at $0.018 per question on average ($0.029 highest). With the top 5 chunks alone it cost $0.013, but missed conclusions (cannon fire, navy sonar).

`--answers` only checks whether Claude answered, not whether the answer is complete, so read the answers after changing retrieval or the prompt.
- `api/main.py`: `POST /ask`, local only, with free tests in `tests/test_api.py`. Tested with a stand-in for Claude, not yet with the real one.

Next: before going public, add a limit per visitor, connection pooling and hosting. Also being considered: logging unanswered questions, scheduled updates, follow-up questions.

## Commands

- `uv sync`: install (Python 3.12+)
- `uv run python -m rag.chunk`: rebuild `data/chunks.json`
- `uv run python -m ingest.load`: re-embed all chunks and replace the Neon table's contents
- `uv run python -m rag.evaluate`: run the test questions through search; add `--answers` to have Claude answer them (costs money)
- `uv run python -m rag.llm "question"`: answer one question
- `uv run fastapi dev api/main.py`: run the API at http://127.0.0.1:8000
- `uv run pytest`: run the API tests (free, no network)

## Planned structure

Shared logic lives in `rag/`. The notebook, loader and API import from it, so don't put reusable logic in notebook cells. Create files when their step is reached.

- `rag/`: `chunk.py`, `config.py`, `embed.py`, `retrieval.py`, `evaluate.py`, `llm.py` (exist)
- `ingest/`: `extract.groq`, `load.py` (exist)
- `notebooks/explore.ipynb` (exists): try questions and inspect the retrieved chunks
- `eval/questions.json` (exists): test questions and the pages that should come back
- `api/main.py` (exists): FastAPI, `POST /ask`
- `schema.sql` (exists): Neon table, applied by the loader

## Build order

1. Chunker (done)
2. `schema.sql`, `rag/embed.py`, `ingest/load.py`: embed the chunks and load them into Neon with pgvector (done)
3. `rag/retrieval.py` and the notebook: test 15-20 real questions before adding an LLM (done)
4. `rag/llm.py`: answer only from the retrieved chunks, with links, or say it doesn't know
5. `api/main.py`: a thin layer over `rag/` (done, local only)

Possible later: keyword search alongside vectors (for names like "J59"; J35 is not in the content), a chat UI, automatic re-syncing.

## Decided

- Store vectors in Neon; serve with FastAPI; explore in a notebook first.
- Embedding model: OpenAI `text-embedding-3-small` (1,536 dimensions), which sets the table's vector size.
- LLM: Claude Sonnet 5.6 (`claude-sonnet-5-6`), set in `rag/config.py`.
- `data/` is not committed. It is generated from Sanity.
- Links are kept in `metadata.links`, not in the embedded text, where they were 31% of all characters.
- Long blocks are split at sentences or newlines. There is no overlap between chunks; add it only if retrieval tests show a need.

## Still open: ask the user

- Whether the GitHub repo will be public or private.
- Whether this is a portfolio project or meant for the live Orcasound site.

## Things to know

- Chunk IDs are positional (`documentId#0`), so they shift when a post changes. When reloading a document, delete all its old chunks before inserting new ones.
- With so few rows, exact vector search is enough; no vector index is needed yet.
- URLs in the metadata are relative (`/blog/...`). `search()` adds `SITE_URL`; the live site redirects these paths to its current URLs (all 111 worked on 2026-12-28).
- A score cutoff can't decide whether a question is answerable: "Who was Ruffles?" finds the right page at 0.349, while the unanswerable J35 question scores 0.479. The LLM must judge from the chunks.
- Part of "Gray Whale Call Catalog" is a long reference list. Exclude those chunks if they crowd out better results.
- `extract.groq` doesn't extract the site's newer Audio block, so its text is missing.
- `extract.groq` hasn't been automated. Fetching through Sanity's HTTP API is an option; check whether the dataset is readable without a token.

## Working preferences

- Discuss the approach before implementing a new step.
- Secrets (`DATABASE_URL`, `OPENAI_API_KEY`, LLM key) go in `.env`, which is gitignored. Never ask for them in chat or print them.
