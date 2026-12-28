# orcasound-rag

Question answering over Orcasound's blog posts and projects, using retrieval-augmented generation (RAG).

## Status

- [x] Chunk the exported documents
- [ ] Embed the chunks and load them into Neon
- [ ] Test retrieval in a notebook
- [ ] Generate answers with an LLM
- [ ] Serve answers with FastAPI

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync
```

## Chunking

1. Run `ingest/extract.groq` against the Sanity dataset and save the result as `data/chunks-input.json`.
2. Run:

   ```sh
   uv run python -m rag.chunk
   ```

This writes `data/chunks.json`. The `data/` folder is not committed, because everything in it can be regenerated.
