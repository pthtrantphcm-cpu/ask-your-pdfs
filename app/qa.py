"""Controller: question in, answer with verified citations out. Routes and UI stay thin."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import llm
from .config import Settings
from .documents import IndexReport, build_index, load_index, save_index
from .retrieval import Retriever

NOT_FOUND_MESSAGE = "I couldn't find this in the documents."


@dataclass
class Source:
    n: int              # the number used in the answer text, e.g. [2]
    file: str
    page: int
    snippet: str


@dataclass
class Answer:
    answer: str
    found: bool
    sources: list[Source] = field(default_factory=list)


class QAService:
    def __init__(self, settings: Settings):
        self.settings = settings
        chunks = load_index(settings.index_file)
        if not chunks:
            chunks, _ = self._rebuild()
        self.retriever = Retriever(chunks)

    def _rebuild(self):
        chunks, report = build_index(self.settings.docs_dir)
        save_index(chunks, self.settings.index_file)
        return chunks, report

    def reindex(self) -> IndexReport:
        chunks, report = self._rebuild()
        self.retriever = Retriever(chunks)
        return report

    def documents(self) -> list[dict]:
        pages: dict[str, set[int]] = {}
        for c in self.retriever.chunks:
            pages.setdefault(c.file, set()).add(c.page)
        return [{"file": f, "pages_indexed": len(p)} for f, p in sorted(pages.items())]

    def ask(self, question: str) -> Answer:
        question = question.strip()[: self.settings.max_question_chars]
        hits = self.retriever.search(question, self.settings.top_k)
        # Nothing scores well: answer "not found" without spending a model call
        if not hits or hits[0].score < self.settings.min_score:
            return Answer(NOT_FOUND_MESSAGE, found=False)

        raw = llm.complete(self.settings, question, [h.chunk.text for h in hits])
        if raw.strip() == llm.NOT_FOUND or not raw.strip():
            return Answer(NOT_FOUND_MESSAGE, found=False)

        # Keep only citations that point at passages we actually sent
        cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", raw) if 1 <= int(n) <= len(hits)})
        clean = re.sub(r"\[(\d+)\]", lambda m: m.group(0) if 1 <= int(m.group(1)) <= len(hits) else "", raw)
        if not cited:
            # An answer with no checkable source is not shown as an answer
            return Answer(NOT_FOUND_MESSAGE, found=False)
        sources = [Source(n, hits[n - 1].chunk.file, hits[n - 1].chunk.page,
                          hits[n - 1].chunk.text[:280]) for n in cited]
        return Answer(clean.strip(), found=True, sources=sources)
