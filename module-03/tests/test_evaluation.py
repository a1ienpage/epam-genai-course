from eventdesk.evaluation import score_case


def test_evaluation_distinguishes_partial_retrieval_from_complete_evidence():
    case = {
        "answerable": True,
        "expected_documents": ["teams", "registration"],
        "checks": [["two to four", "2 to 4"], ["accepted"]],
    }
    result = {
        "status": "answered",
        "answer": "Two to four members.",
        "sources": [{"chunk": {"document_id": "teams"}}],
    }
    score = score_case(case, result)
    assert score["source_recall"] == 0.5
    assert score["all_expected_sources"] is False
    assert score["answerability_correct"] is True
    assert score["answer_checks_passed"] is False


def test_refusal_passes_only_when_question_is_unanswerable():
    result = {"status": "not_documented", "answer": "Not in the documents.", "sources": []}
    assert score_case({"answerable": False}, result)["answerability_correct"]
    assert not score_case({"answerable": True}, result)["answerability_correct"]
