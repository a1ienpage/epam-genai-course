import math
from dataclasses import dataclass
from pathlib import Path

from eventdesk.store import SearchHit

MODEL = 'Xenova/ms-marco-MiniLM-L-6-v2'


@dataclass
class RerankedHit(SearchHit):
    rerank_score: float = 0.0


def select_context(hits, scores, threshold=0, limit=5):
    if len(hits) != len(scores):
        raise ValueError('Every candidate must have exactly one score')
    if not all(math.isfinite(float(score)) for score in scores):
        raise ValueError('Scores must be finite')
    pairs = sorted(zip(hits, scores), key=lambda pair: float(pair[1]), reverse=True)
    return [RerankedHit(hit.score, hit.chunk, hit.keyword_score, hit.fusion_score, float(score))
            for hit, score in pairs if score >= threshold][:limit]


class Reranker:
    def __init__(self):
        from fastembed.rerank.cross_encoder import TextCrossEncoder
        self.model = TextCrossEncoder(MODEL,
            cache_dir=str(Path(__file__).resolve().parents[1] / '.cache' / 'reranker'),
            threads=4, providers=['CPUExecutionProvider'])

    def score(self, question, hits):
        if not hits:
            return []
        return [float(score) for score in self.model.rerank(question,
            [hit.chunk['text'] for hit in hits], batch_size=16)]
