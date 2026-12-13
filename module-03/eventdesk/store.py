"""Persistent local Qdrant collections with an atomic active-index pointer."""

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from qdrant_client import QdrantClient, models

from eventdesk.documents import Chunk


@dataclass
class SearchHit:
    score: float
    chunk: dict
    keyword_score: float = 0.0
    fusion_score: float = 0.0


def dataset_hash(chunks: list[Chunk]) -> str:
    data = json.dumps([chunk.payload() for chunk in chunks], sort_keys=True).encode()
    return hashlib.sha256(data).hexdigest()


class VectorStore:
    def __init__(self, path: Path):
        path.mkdir(parents=True, exist_ok=True)
        self.client = QdrantClient(path=str(path / "qdrant"))
        self.manifest_path = path / "index.json"

    def info(self) -> dict:
        if not self.manifest_path.exists():
            return {}
        return json.loads(self.manifest_path.read_text(encoding="utf-8"))

    def rebuild(self, chunks: list[Chunk], vectors: list[list[float]], model: str) -> dict:
        if not chunks or len(chunks) != len(vectors) or not vectors[0]:
            raise ValueError("Chunks and vectors must be nonempty and have matching lengths")
        size = len(vectors[0])
        if any(len(v) != size or not all(math.isfinite(x) for x in v) for v in vectors):
            raise ValueError("Invalid vectors: inconsistent dimensions or nonfinite values")
        previous = self.info()
        name = f"eventdesk_{uuid4().hex}"
        self.client.create_collection(
            name, vectors_config=models.VectorParams(size=size, distance=models.Distance.COSINE)
        )
        try:
            self.client.upsert(
                name,
                points=[
                    models.PointStruct(id=chunk.id, vector=vector, payload=chunk.payload())
                    for chunk, vector in zip(chunks, vectors, strict=True)
                ],
                wait=True,
            )
            manifest = {
                "collection": name,
                "embedding_model": model,
                "dimensions": size,
                "documents": len({c.document_id for c in chunks}),
                "chunks": len(chunks),
                "dataset_hash": dataset_hash(chunks),
                "metric": "cosine similarity",
                "built_at": datetime.now(timezone.utc).isoformat(),
            }
            pending = self.manifest_path.with_suffix(".tmp")
            pending.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            pending.replace(self.manifest_path)
        except Exception:
            self.client.delete_collection(name)
            raise
        if previous.get("collection"):
            self.client.delete_collection(previous["collection"])
        return manifest

    def search(self, vector: list[float], model: str, limit=5, min_score=0.45) -> list[SearchHit]:
        info = self.info()
        if not info:
            raise ValueError("No index found. Build the index first.")
        if info["embedding_model"] != model:
            raise ValueError("The embedding model changed. Rebuild the index.")
        if len(vector) != info["dimensions"]:
            raise ValueError("Query vector dimension does not match the index")
        results = self.client.query_points(
            info["collection"],
            query=vector,
            limit=limit,
            score_threshold=min_score,
            with_payload=True,
        ).points
        return [SearchHit(float(point.score), point.payload) for point in results]

    def close(self):
        self.client.close()
