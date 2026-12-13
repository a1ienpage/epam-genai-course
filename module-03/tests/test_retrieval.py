from eventdesk.retrieval import expand_leading_document, rank_hits
from eventdesk.store import SearchHit


def test_keyword_match_can_rescue_a_lower_ranked_semantic_candidate():
    hits = [
        SearchHit(
            0.9, {"text": "The final presentation starts after lunch.", "reference": "demo:1"}
        ),
        SearchHit(0.8, {"text": "Teams receive certificates.", "reference": "prizes:1"}),
        SearchHit(0.7, {"text": "No GPU server is provided.", "reference": "equipment:1"}),
        SearchHit(0.6, {"text": "The east entrance is accessible.", "reference": "venue:1"}),
    ]
    ranked = rank_hits("Are GPUs provided?", hits, limit=2)
    assert ranked[0].chunk["reference"] == "equipment:1"
    assert ranked[0].keyword_score > 0
    assert ranked[0].score == 0.7


def test_without_keyword_overlap_semantic_order_is_preserved():
    hits = [
        SearchHit(0.9, {"text": "Alpha beta", "reference": "a:1"}),
        SearchHit(0.8, {"text": "Gamma delta", "reference": "b:1"}),
    ]
    assert [h.chunk["reference"] for h in rank_hits("unicorn", hits, 2)] == ["a:1", "b:1"]


def test_empty_candidate_set_stays_empty():
    assert rank_hits("Question", [], 5) == []


def test_other_sections_of_leading_document_are_kept_in_context():
    candidates = [
        SearchHit(0.9, {"document_id": "equipment", "reference": "equipment:3"}),
        SearchHit(0.8, {"document_id": "judging", "reference": "judging:2"}),
        SearchHit(0.7, {"document_id": "privacy", "reference": "privacy:2"}),
        SearchHit(0.6, {"document_id": "equipment", "reference": "equipment:1"}),
        SearchHit(0.5, {"document_id": "equipment", "reference": "equipment:2"}),
    ]
    expanded = expand_leading_document(candidates[:3], candidates, 5)
    assert [h.chunk["reference"] for h in expanded[:3]] == [
        "equipment:3",
        "equipment:1",
        "equipment:2",
    ]
    assert len(expanded) == 5
