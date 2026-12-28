# orcasound-rag

Question answering over Orcasound's blog posts and projects, using retrieval-augmented generation (RAG).

## Status

- [x] Chunk the exported documents
- [x] Embed the chunks and load them into Neon
- [x] Test retrieval in a notebook
- [x] Generate answers with an LLM
- [x] Serve answers with FastAPI (local only)

## Setup

Do this once, after cloning. Requires [uv](https://docs.astral.sh/uv/).

1. Install the project:

   ```sh
   uv sync
   ```

2. Create your `.env` file, then fill in `DATABASE_URL` (from [Neon](https://console.neon.tech)), `OPENAI_API_KEY` and `ANTHROPIC_API_KEY`:

   ```sh
   cp .env.example .env
   ```

3. Run the query in `ingest/extract.groq` against the Sanity dataset and save the result as `data/chunks-input.json`. Create the `data/` folder if it doesn't exist; it is not committed, because everything in it can be regenerated.

4. Build the chunks:

   ```sh
   uv run python -m rag.chunk
   ```

   This reads `data/chunks-input.json` and writes `data/chunks.json`.

5. Embed the chunks and load them into Neon:

   ```sh
   uv run python -m ingest.load
   ```

   This creates the `chunks` table if needed and replaces everything in it.

## Trying the search

- Open `notebooks/explore.ipynb` and select the `.venv` kernel to ask Claude questions (about 2 cents each) and read the chunks behind the answers.
- Run the test questions in `eval/questions.json`:

  ```sh
  uv run python -m rag.evaluate
  ```

## Asking questions

```sh
uv run python -m rag.llm "Who was Ruffles?"
```

To have Claude answer every test question, run `uv run python -m rag.evaluate --answers`. This makes one paid request per question.

## Running the API

The API is in `api/main.py`. Finish the setup first, and make sure `.env` has `DATABASE_URL`, `OPENAI_API_KEY` and `ANTHROPIC_API_KEY`. The server won't start without all three.

1. From the project folder, start the server:

   ```sh
   uv run fastapi dev api/main.py
   ```

   Don't use `python api/main.py`: it exits without starting a server.

2. Open http://127.0.0.1:8000/docs, choose **POST /ask**, then **Try it out**. Enter a question and click **Execute**.

   Or, from a second terminal:

   ```sh
   curl http://127.0.0.1:8000/ask -H "Content-Type: application/json" -d '{"question": "Who was Ruffles?"}'
   ```

3. Press **Ctrl+C** in the first terminal to stop the server.

The server restarts by itself when you edit the code. If port 8000 is in use, add `--port 8001` to the command and use that port in the addresses.

Each question costs about 2 cents. The API has no login or limit per visitor yet, so don't make it public.

To run the API tests, which are free, use `uv run pytest`.

## Updating

The chunks and the database don't update on their own. Update them when:

- **Posts or projects change in Sanity:** repeat steps 3 to 5 of the setup.
- **`ingest/extract.groq` changes:** repeat steps 3 to 5.
- **`rag/chunk.py` changes:** repeat steps 4 and 5.
- **The embedding model changes:** update `rag/config.py` and repeat step 5. If the vector size also changes, update `schema.sql` and drop the `chunks` table first.
