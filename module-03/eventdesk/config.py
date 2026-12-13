"""Project-local paths and environment configuration."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    data_dir: Path = ROOT / "data" / "knowledge"
    storage_dir: Path = ROOT / "storage"
    cache_dir: Path = ROOT / ".cache" / "embeddings"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    llm_provider: str = "ollama"
    llm_url: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen3:4b"
    api_key: str = ""
    top_k: int = 5
    min_score: float = 0.45
    retrieval_mode: str = "hybrid"

    def __post_init__(self):
        if not 1 <= self.top_k <= 10 or not -1 <= self.min_score <= 1:
            raise ValueError("TOP_K must be 1–10 and MIN_SCORE must be between -1 and 1")
        if self.retrieval_mode not in {"dense", "hybrid"}:
            raise ValueError("RETRIEVAL_MODE must be dense or hybrid")

    @classmethod
    def from_env(cls):
        load_dotenv(ROOT / ".env")
        return cls(
            embedding_model=os.getenv("EMBEDDING_MODEL", cls.embedding_model),
            llm_provider=os.getenv("LLM_PROVIDER", cls.llm_provider),
            llm_url=os.getenv("LLM_BASE_URL", cls.llm_url),
            llm_model=os.getenv("LLM_MODEL", cls.llm_model),
            api_key=os.getenv("LLM_API_KEY", ""),
            top_k=int(os.getenv("TOP_K", "5")),
            min_score=float(os.getenv("MIN_SCORE", "0.45")),
            retrieval_mode=os.getenv("RETRIEVAL_MODE", "hybrid"),
        )
