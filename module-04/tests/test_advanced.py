import pytest

from advanced_rag.metrics import evaluate_context, relative_gain
from advanced_rag.reranker import select_context
from eventdesk.store import SearchHit


def test_precision_and_coverage_are_different_and_empty_is_zero():
    case = {"relevant": ["a:1", "b:1"], "evidence_groups": [["a:1"], ["b:1"]]}
    score = evaluate_context(case, ["a:1", "noise:1"])
    assert score["precision"] == 0.5
    assert score["coverage"] == 0.5
    assert evaluate_context(case, [])["precision"] == 0
    assert evaluate_context(case, [])["coverage"] == 0
    assert evaluate_context(case, ["a:1", "a:1"])["coverage"] == 0.5


def test_relative_gain_is_not_percentage_point_difference():
    assert relative_gain(0.4, 0.6) == pytest.approx(0.5)


def test_low_relevance_is_removed_without_rewriting_cosine_scores():
    hits = [SearchHit(0.9, {"reference": "wrong:1"}),
            SearchHit(0.7, {"reference": "right:1"})]
    selected = select_context(hits, [-5.0, 2.0], threshold=0, limit=5)
    assert len(selected) == 1
    assert selected[0].chunk["reference"] == "right:1"
    assert selected[0].score == 0.7
    assert selected[0].rerank_score == 2


def test_all_rejected_is_empty_and_bad_score_count_is_an_error():
    hits = [SearchHit(0.9, {"reference": "a:1"})]
    assert select_context(hits, [-5], threshold=0) == []
    with pytest.raises(ValueError):
        select_context(hits, [], threshold=0)
