"""HTTP layer only: validate input, call the controller, shape the response."""
from __future__ import annotations

from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import ROOT, load_settings
from .llm import LLMError
from .qa import QAService

app = FastAPI(title="Ask your PDFs", version="1.0.0")


@lru_cache
def service() -> QAService:
    return QAService(load_settings())


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.get("/api/health")
def health():
    s = service().settings
    return {"status": "ok", "provider": s.llm_provider, "chunks": len(service().retriever.chunks)}


@app.get("/api/documents")
def documents():
    return service().documents()


@app.post("/api/ask")
def ask(req: AskRequest):
    try:
        return asdict(service().ask(req.question))
    except LLMError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.post("/api/reindex")
def reindex():
    return asdict(service().reindex())


@app.get("/files/{name}")
def pdf_file(name: str):
    # Only serve PDFs that are actually in DOCS_DIR (blocks ../ path tricks)
    docs = service().settings.docs_dir.resolve()
    path = (docs / name).resolve()
    if path.parent != docs or path.suffix.lower() != ".pdf" or not path.is_file():
        raise HTTPException(status_code=404)
    return FileResponse(path, media_type="application/pdf")


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


app.mount("/static", StaticFiles(directory=Path(ROOT / "static")), name="static")
