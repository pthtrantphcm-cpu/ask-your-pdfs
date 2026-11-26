"""Runtime settings, read once from environment variables (or a .env file next to the project)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader so the demo has no extra dependency. Real env vars win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    docs_dir: Path
    index_file: Path
    llm_provider: str          # "anthropic" | "openai" | "ollama" | "mock"
    anthropic_api_key: str
    anthropic_model: str
    openai_api_key: str
    openai_model: str
    ollama_url: str
    ollama_model: str
    top_k: int                 # passages sent to the model
    min_score: float           # below this BM25 score we answer "not found" without calling the model
    max_question_chars: int


def load_settings() -> Settings:
    _load_dotenv(ROOT / ".env")
    env = os.environ
    return Settings(
        docs_dir=Path(env.get("DOCS_DIR", ROOT / "sample_docs")),
        index_file=Path(env.get("INDEX_FILE", ROOT / "data" / "index.json")),
        llm_provider=env.get("LLM_PROVIDER", "mock").lower(),
        anthropic_api_key=env.get("ANTHROPIC_API_KEY", ""),
        anthropic_model=env.get("ANTHROPIC_MODEL", "claude-haiku-5-5"),
        openai_api_key=env.get("OPENAI_API_KEY", ""),
        openai_model=env.get("OPENAI_MODEL", ""),
        ollama_url=env.get("OLLAMA_URL", "http://localhost:11434"),
        ollama_model=env.get("OLLAMA_MODEL", "qwen2.5:7b"),
        top_k=int(env.get("TOP_K", "5")),
        min_score=float(env.get("MIN_SCORE", "1.0")),
        max_question_chars=int(env.get("MAX_QUESTION_CHARS", "500")),
    )
