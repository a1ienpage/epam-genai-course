"""Transparent baseline checks; phrase matching is not a semantic quality judge."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def score_case(case: dict, result: dict) -> dict:
    expected = set(case.get("expected_documents", []))
    found = {source["chunk"]["document_id"] for source in result["sources"]}
    answer = " ".join(result["answer"].lower().split())
    checks = case.get("checks", [])
    answered = result["status"] == "answered"
    refused = result["status"] in {"not_documented", "no_context"}
    return {
        "source_recall": len(expected & found) / len(expected) if expected else None,
        "all_expected_sources": expected.issubset(found) if expected else None,
        "answerability_correct": answered if case["answerable"] else refused,
        "answer_checks_passed": all(
            any(term.lower() in answer for term in group) for group in checks
        )
        if checks
        else None,
    }


def evaluate(app, cases_path: Path, output_path: Path, retrieval_only=False):
    from eventdesk.llm import SYSTEM_PROMPT

    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    records = []
    for index, case in enumerate(cases, 1):
        print(f"[{index}/{len(cases)}] {case['id']}: {case['question']}", flush=True)
        try:
            if retrieval_only:
                from dataclasses import asdict

                hits = app.retrieve(case["question"])
                result = {
                    "status": "retrieval_only",
                    "answer": "",
                    "sources": [asdict(hit) for hit in hits],
                }
            else:
                result = app.ask(case["question"])
            scores = score_case(case, result)
            if retrieval_only:
                scores["answerability_correct"] = None
                scores["answer_checks_passed"] = None
            records.append({"id": case["id"], "expected": case, "result": result, "scores": scores})
        except (RuntimeError, ValueError) as exc:
            records.append({"id": case["id"], "error": str(exc)})

    def mean(key):
        values = [
            record["scores"][key]
            for record in records
            if "scores" in record and record["scores"].get(key) is not None
        ]
        return round(sum(values) / len(values), 4) if values else None

    report = {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "mode": "retrieval_only" if retrieval_only else "end_to_end",
        "system_prompt_sha256": hashlib.sha256(SYSTEM_PROMPT.encode()).hexdigest(),
        "settings": {
            "embedding_model": app.settings.embedding_model,
            "llm_model": app.settings.llm_model,
            "llm_provider": app.settings.llm_provider,
            "top_k": app.settings.top_k,
            "min_score": app.settings.min_score,
            "retrieval_mode": app.settings.retrieval_mode,
        },
        "index": app.store.info(),
        "summary": {
            "cases": len(cases),
            "errors": sum("error" in r for r in records),
            "mean_expected_source_recall": mean("source_recall"),
            "all_expected_sources_rate": mean("all_expected_sources"),
            "answerability_agreement": mean("answerability_correct"),
            "phrase_check_rate": mean("answer_checks_passed"),
        },
        "limitations": "Small development set; phrase checks are lexical heuristics, not factual "
        "accuracy. Errors are counted separately, not as successful refusals. "
        "Document relevance labels are not exhaustive. Review answers manually.",
        "records": records,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    return report
