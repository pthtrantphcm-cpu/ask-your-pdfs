"""Model layer: turn PDFs into page-aware text chunks and persist them as a JSON index."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from pypdf import PdfReader

CHUNK_CHARS = 900       # roughly 200 tokens: small enough to cite precisely, big enough to keep context
OVERLAP_CHARS = 150


@dataclass
class Chunk:
    id: str
    file: str           # file name inside DOCS_DIR
    page: int           # 1-based page number, used for citations and #page= links
    text: str


@dataclass
class IndexReport:
    files: int
    pages: int
    chunks: int
    skipped_pages: list[str]    # pages with no extractable text (likely scanned images)


def _clean(text: str) -> str:
    text = text.replace("­", "")                 # soft hyphens from PDF layout
    text = re.sub(r"-\n(?=\w)", "", text)              # re-join words broken across lines
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_page(text: str, size: int = CHUNK_CHARS, overlap: int = OVERLAP_CHARS) -> list[str]:
    """Split one page into overlapping windows, preferring to cut at sentence ends."""
    if len(text) <= size:
        return [text] if text else []
    parts, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            cut = max(text.rfind(". ", start, end), text.rfind("\n", start, end))
            if cut > start + size // 2:
                end = cut + 1
        parts.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [p for p in parts if p]


def build_index(docs_dir: Path) -> tuple[list[Chunk], IndexReport]:
    chunks: list[Chunk] = []
    pages_total, skipped = 0, []
    pdfs = sorted(p for p in docs_dir.glob("*.pdf") if p.is_file())
    for pdf in pdfs:
        reader = PdfReader(str(pdf))
        for page_no, page in enumerate(reader.pages, start=1):
            pages_total += 1
            text = _clean(page.extract_text() or "")
            if len(text) < 20:
                skipped.append(f"{pdf.name} p.{page_no}")
                continue
            for i, part in enumerate(split_page(text)):
                cid = hashlib.sha1(f"{pdf.name}:{page_no}:{i}".encode()).hexdigest()[:12]
                chunks.append(Chunk(id=cid, file=pdf.name, page=page_no, text=part))
    return chunks, IndexReport(len(pdfs), pages_total, len(chunks), skipped)


def save_index(chunks: list[Chunk], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([asdict(c) for c in chunks], ensure_ascii=False), encoding="utf-8")


def load_index(path: Path) -> list[Chunk]:
    if not path.exists():
        return []
    return [Chunk(**c) for c in json.loads(path.read_text(encoding="utf-8"))]
