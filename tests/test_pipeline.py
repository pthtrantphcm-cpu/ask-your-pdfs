"""End-to-end checks with the mock provider: no network, no API key."""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    os.environ["LLM_PROVIDER"] = "mock"
    os.environ["DOCS_DIR"] = str(ROOT / "sample_docs")
    os.environ["INDEX_FILE"] = str(tmp_path_factory.mktemp("idx") / "index.json")
    from fastapi.testclient import TestClient
    from app import main
    main.service.cache_clear()
    return TestClient(main.app)


def test_split_page_overlaps_and_respects_size():
    from app.documents import split_page
    text = ("This is a sentence about leave. " * 80).strip()
    parts = split_page(text, size=300, overlap=50)
    assert len(parts) > 1
    assert all(len(p) <= 300 for p in parts)


def test_tokenizer_stems_and_drops_stopwords():
    from app.retrieval import tokenize
    assert tokenize("How many days of annual leave?") == ["many", "day", "annual", "leave"]


def test_documents_are_indexed(client):
    docs = client.get("/api/documents").json()
    assert {d["file"] for d in docs} == {"employee_handbook.pdf", "expense_and_travel_policy.pdf",
                                         "it_security_policy.pdf"}


@pytest.mark.parametrize("question,file,needle", [
    ("How many days of annual leave do I get?", "employee_handbook.pdf", "15 days"),
    ("Who approves an expense of 5,000,000 VND?", "expense_and_travel_policy.pdf", "department head"),
    ("What should I do if my laptop is stolen?", "it_security_policy.pdf", "within one hour"),
])
def test_answers_cite_the_right_document(client, question, file, needle):
    r = client.post("/api/ask", json={"question": question}).json()
    assert r["found"] is True
    assert r["sources"][0]["file"] == file
    assert needle in r["answer"]
    assert "[1]" in r["answer"]


def test_unrelated_question_is_not_answered(client):
    r = client.post("/api/ask", json={"question": "What is the capital of Australia?"}).json()
    assert r["found"] is False


def test_pdf_route_blocks_path_traversal(client):
    assert client.get("/files/..%2Fapp%2Fconfig.py").status_code == 404
    assert client.get("/files/employee_handbook.pdf").status_code == 200


def test_invalid_citations_are_removed(monkeypatch, client):
    from app import llm, main
    monkeypatch.setattr(llm, "complete", lambda s, q, p: "You get 15 days [1][9].")
    r = client.post("/api/ask", json={"question": "annual leave days"}).json()
    assert r["answer"] == "You get 15 days [1]."
    assert [s["n"] for s in r["sources"]] == [1]


def test_answer_without_citation_is_rejected(monkeypatch, client):
    from app import llm
    monkeypatch.setattr(llm, "complete", lambda s, q, p: "You get lots of leave.")
    r = client.post("/api/ask", json={"question": "annual leave days"}).json()
    assert r["found"] is False


def test_ollama_provider_sends_chat_request(monkeypatch):
    from dataclasses import replace
    from app import llm
    from app.config import load_settings
    seen = {}

    class R:
        def raise_for_status(self): pass
        def json(self): return {"message": {"content": "Answer [1]"}}

    def fake_post(url, json, timeout):
        seen["url"], seen["model"] = url, json["model"]
        return R()

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    s = replace(load_settings(), llm_provider="ollama", ollama_url="http://localhost:11434/", ollama_model="qwen2.5:7b")
    assert llm.complete(s, "q", ["p"]) == "Answer [1]"
    assert seen == {"url": "http://localhost:11434/api/chat", "model": "qwen2.5:7b"}
