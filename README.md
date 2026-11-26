# Ask your PDFs

A small question-answering app over your own PDF documents. Every answer cites the file and page it came from, and when the documents don't contain the answer, the app says so instead of guessing.

The demo ships with three policy documents for a fictional company (employee handbook, expense policy, IT security policy). Point it at your own folder of PDFs and it works the same way.

![Screenshot](docs/screenshot.png)

## What it does

- Reads every PDF in a folder, page by page, and splits the text into short passages.
- For each question, finds the most relevant passages with BM25 keyword search.
- Sends only those passages to the model (Claude, OpenAI, or a local model through Ollama) with strict instructions: answer from the passages, cite each sentence, or reply that the answer isn't there.
- Checks the model's citations against the passages it was actually given. Citations that point nowhere are removed, and an answer with no valid citation is not shown as an answer.
- Shows the sources with a link that opens the PDF at the right page.

## How it works

```
PDF folder ──► extract text per page ──► split into ~900-char passages ──► JSON index
                                                                              │
question ──► BM25 search (top 5) ──► score too low? ──► "not in the documents" │
                     │                                                         │
                     └──► model call with numbered passages ──► verify [n] citations ──► answer + sources
```

Two decisions worth explaining:

- **BM25 instead of embeddings.** Policy and handbook questions usually use the same words as the documents, and keyword search handles that well with no embedding API, no GPU and no extra cost. A small synonym list covers the common mismatches ("work from home" vs "remote work"). An embedding retriever can be dropped in behind the same `search()` method when the documents need it.
- **"Not found" happens twice.** If no passage scores above `MIN_SCORE`, the app answers "not found" without calling the model at all. If passages are found but don't contain the answer, the model is told to reply `NOT_FOUND`. Both paths show the same honest message.

## Run it locally

Requires Python 3.10+.

```bash
pip install -r requirements.txt
cp .env.example .env          # then set LLM_PROVIDER and your API key
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000.

For a fully offline setup, install [Ollama](https://ollama.com), run `ollama pull qwen2.5:7b`, and set `LLM_PROVIDER=ollama`. No API key, and the documents never leave your machine.

With `LLM_PROVIDER=mock` (the default) it runs with no API key: it returns the best-matching passage as the answer. That is useful for trying the search and the UI, not for real answers.

On Windows you can double-click `run_demo.bat` (mock) or `run_demo_ollama.bat` (local model through Ollama).

### With Docker

```bash
docker build -t ask-your-pdfs .
docker run -p 8000:8000 --env-file .env ask-your-pdfs
```

To use your own documents, mount them: `-v /path/to/pdfs:/app/sample_docs`, then call `POST /api/reindex`.

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `LLM_PROVIDER` | `mock` | `anthropic`, `openai`, `ollama` or `mock` |
| `ANTHROPIC_API_KEY` | | Needed for `anthropic` |
| `ANTHROPIC_MODEL` | `claude-haiku-5-5` | Any Claude model name |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | | Both needed for `openai` |
| `OLLAMA_URL` / `OLLAMA_MODEL` | `http://localhost:11434` / `qwen2.5:7b` | Local model, no API key, nothing leaves the machine |
| `DOCS_DIR` | `sample_docs/` | Folder of PDFs to index |
| `INDEX_FILE` | `data/index.json` | Where the passage index is stored |
| `TOP_K` | `5` | Passages sent to the model per question |
| `MIN_SCORE` | `1.0` | Below this BM25 score, answer "not found" without a model call |

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/ask` | `{"question": "..."}` → `{answer, found, sources[]}` |
| `GET` | `/api/documents` | Indexed files and page counts |
| `POST` | `/api/reindex` | Re-read the documents folder |
| `GET` | `/api/health` | Provider in use and number of passages |
| `GET` | `/files/{name}` | Serves a PDF from the documents folder (no path traversal) |

## Project layout

```
app/
  config.py      settings from environment / .env
  documents.py   PDF → page-aware passages, index save/load
  retrieval.py   tokenizer, synonyms, BM25 search
  llm.py         Claude / OpenAI / Ollama / mock providers, system prompt
  qa.py          the controller: search, call model, verify citations
  main.py        FastAPI routes only
static/index.html  single-page UI, no build step
scripts/make_sample_docs.py  generates the fictional demo PDFs
tests/test_pipeline.py       end-to-end tests with the mock provider
```

## Tests

```bash
pytest -q
```

The tests run with the mock provider, so they need no network. They cover chunking, tokenizing, that each sample question is answered from the right document, that an unrelated question is refused, that invalid citations are stripped, and that the PDF route can't be used to read other files.

## Limitations and next steps

- Scanned PDFs (images with no text layer) are skipped and listed in the reindex report. Adding OCR (Tesseract or a cloud OCR API) is the usual next step.
- Tables inside PDFs are read as plain text, so answers about table cells can be weak.
- There is no login. For internal use, put it behind your SSO or add per-group document access.
- The documents are treated as data, and the prompt tells the model to ignore instructions inside them, but a production deployment should also restrict who can add documents.

## License

MIT
