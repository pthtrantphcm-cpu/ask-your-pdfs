"""Find the passages most relevant to a question.

BM25 keyword search: no embedding API, no GPU, works offline and is easy to explain to a client.
It does well on policy and handbook text, where people ask with the same words the documents use.
For fuzzier questions, swap in an embedding retriever behind the same `search()` interface.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from .documents import Chunk

STOPWORDS = set("""
a an and are as at be by can do does for from has have how i if in is it its may me my of on or our
should that the their them there they this to was we what when where which who why will with you your
""".split())


# Words people ask with vs. words policies are written with. Applied to the question only.
SYNONYMS = {
    "home": ["remote"], "wfh": ["remote"], "vacation": ["leave", "annual"], "holiday": ["leave"],
    "computer": ["laptop", "device"], "pc": ["laptop", "device"], "phone": ["device", "mobile"],
    "reimburse": ["expense", "claim"], "refund": ["expense", "claim"], "boss": ["manager"],
}


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    out = []
    for w in words:
        if w in STOPWORDS or len(w) < 2:
            continue
        # light stemming so "days"/"day" and "approved"/"approve" match
        for suffix in ("ing", "ed", "es", "s"):
            if w.endswith(suffix) and len(w) - len(suffix) >= 3:
                w = w[: -len(suffix)]
                break
        out.append(w)
    return out


@dataclass
class Hit:
    chunk: Chunk
    score: float


class Retriever:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self._bm25 = BM25Okapi([tokenize(c.text) for c in chunks]) if chunks else None

    def search(self, question: str, k: int = 5) -> list[Hit]:
        if not self._bm25:
            return []
        q = tokenize(question)
        q += [syn for w in q for syn in SYNONYMS.get(w, [])]
        if not q:
            return []
        scores = self._bm25.get_scores(q)
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [Hit(self.chunks[i], float(scores[i])) for i in ranked if scores[i] > 0]
