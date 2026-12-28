# orcasound-rag

Question answering (RAG) over Orcasound's published blog posts and projects. The content comes from the Sanity dataset behind the Orcasound site, whose code is in a separate repo, `orcahome`. Keep RAG files out of `orcahome`.

## Current state (2026-12-28)

Done:
- `ingest/extract.groq`: Sanity query for published blog posts and projects.
- `rag/chunk.py`: turns `data/chunks-input.json` into `data/chunks.json` (111 documents, 266 chunks, largest 3,854 characters). Ported from a JavaScript version, with identical output.
- `schema.sql`, `rag/config.py`, `rag/embed.py`, `ingest/load.py`: embed the chunks and load them into Neon (266 rows loaded).

Next: `rag/retrieval.py` and the notebook (step 3 below).

## Commands

- `uv sync`: install (Python 3.12+)
- `uv run python -m rag.chunk`: rebuild `data/chunks.json`
- `uv run python -m ingest.load`: re-embed all chunks and replace the Neon table's contents

## Planned structure

Shared logic lives in `rag/`. The notebook, loader and API import from it, so don't put reusable logic in notebook cells. Create files when their step is reached.

- `rag/`: `chunk.py`, `config.py`, `embed.py` (exist), `retrieval.py`, `llm.py`
- `ingest/`: `extract.groq`, `load.py` (exist)
- `notebooks/explore.ipynb`: try questions and inspect the retrieved chunks
- `eval/questions.json`: test questions and the pages that should come back
- `api/main.py`: FastAPI, `POST /ask`
- `schema.sql` (exists): Neon table, applied by the loader

## Build order

1. Chunker (done)
2. `schema.sql`, `rag/embed.py`, `ingest/load.py`: embed the chunks and load them into Neon with pgvector (done)
3. `rag/retrieval.py` and the notebook: test 15-20 real questions before adding an LLM
4. `rag/llm.py`: answer only from the retrieved chunks, with links, or say it doesn't know
5. `api/main.py`: a thin layer over `rag/`

Possible later: keyword search alongside vectors (for names like "J35"), a chat UI, automatic re-syncing.

## Decided

- Store vectors in Neon; serve with FastAPI; explore in a notebook first.
- Embedding model: OpenAI `text-embedding-3-small` (1,536 dimensions), which sets the table's vector size.
- `data/` is not committed. It is generated from Sanity.
- Links are kept in `metadata.links`, not in the embedded text, where they were 31% of all characters.
- Long blocks are split at sentences or newlines. There is no overlap between chunks; add it only if retrieval tests show a need.

## Still open: ask the user

- LLM: a Claude Sonnet model was suggested, not confirmed.
- Whether the GitHub repo will be public or private.
- Whether this is a portfolio project or meant for the live Orcasound site.

## Things to know

- Chunk IDs are positional (`documentId#0`), so they shift when a post changes. When reloading a document, delete all its old chunks before inserting new ones.
- With so few rows, exact vector search is enough; no vector index is needed yet.
- URLs in the metadata are relative (`/blog/...`), so add the site's domain when showing links.
- Part of "Gray Whale Call Catalog" is a long reference list. Exclude those chunks if they crowd out better results.
- `extract.groq` doesn't extract the site's newer Audio block, so its text is missing.
- `extract.groq` hasn't been automated. Fetching through Sanity's HTTP API is an option; check whether the dataset is readable without a token.

## Working preferences

- Discuss the approach before implementing a new step.
- Secrets (`DATABASE_URL`, `OPENAI_API_KEY`, LLM key) go in `.env`, which is gitignored. Never ask for them in chat or print them.
