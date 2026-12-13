"""Combine dense candidate rank with BM25 rank using reciprocal rank fusion."""

import re
from dataclasses import replace

from rank_bm25 import BM25Okapi
from snowballstemmer import stemmer

from eventdesk.store import SearchHit

STOPWORDS = set(
    "a an the is are was were do does did can could i we you it they to of "
    "and or in on at for with from be have has how what when where which my".split()
)
STEMMER = stemmer("english")


def tokens(text: str) -> list[str]:
    words = [word for word in re.findall(r"[a-z0-9]+", text.lower()) if word not in STOPWORDS]
    return STEMMER.stemWords(words)


def rank_hits(question: str, hits: list[SearchHit], limit=5) -> list[SearchHit]:
    if not hits:
        return []
    corpus = [tokens(hit.chunk["text"]) or ["empty"] for hit in hits]
    keyword_scores = BM25Okapi(corpus).get_scores(tokens(question))
    keyword_order = sorted(range(len(hits)), key=lambda i: -keyword_scores[i])
    keyword_ranks = {
        index: rank for rank, index in enumerate(keyword_order, 1) if keyword_scores[index] > 0
    }
    fused = []
    for index, hit in enumerate(hits):
        score = 1 / (60 + index + 1)
        if index in keyword_ranks:
            score += 1 / (60 + keyword_ranks[index])
        fused.append(replace(hit, keyword_score=float(keyword_scores[index]), fusion_score=score))
    return sorted(fused, key=lambda hit: -hit.fusion_score)[:limit]


def expand_leading_document(anchors, candidates, limit=5):
    """Keep up to two other sections of the leading document inside the passage budget."""
    if not anchors:
        return []
    leading = anchors[0].chunk["document_id"]
    siblings = [
        hit
        for hit in candidates
        if hit.chunk["document_id"] == leading
        and hit.chunk["reference"] != anchors[0].chunk["reference"]
    ][:2]
    selected, seen = [], set()
    for hit in [anchors[0], *siblings, *anchors[1:]]:
        reference = hit.chunk["reference"]
        if reference not in seen:
            selected.append(hit)
            seen.add(reference)
    return selected[:limit]
