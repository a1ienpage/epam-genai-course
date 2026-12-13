# Evaluation

These are measured local runs, not example outputs. The dataset and questions are synthetic. The 20 questions were used during development, so these results are not an independent benchmark or a production accuracy claim.

## Artifacts

- [questions.json](questions.json): questions, expected document identifiers, expected answers and simple phrase checks. This file is **not indexed**.
- [retrieval-baseline.json](retrieval-baseline.json): original dense-only retrieval run.
- [end-to-end-baseline.json](end-to-end-baseline.json): original dense-only run with real LLM responses.
- [initial-system-prompt.txt](initial-system-prompt.txt): generation prompt used in that initial run.
- [end-to-end-final.json](end-to-end-final.json): final hybrid retrieval, related-section context and refined prompt; all 20 cases executed against the local model.
- [runtime.json](runtime.json): library versions, actual embedding artifact hash, Ollama model digest and generation settings.

Report timestamps use UTC. These runs were performed on December 14, 2026 in Almaty (UTC+5), so some report timestamps show December 13 UTC.

## Observed results

| Check | Initial dense run | Final run |
| --- | --- | --- |
| Questions executed | 20 | 20 |
| Request/validation errors | 0 | 0 |
| All annotated source documents found | 19/20 | 20/20 |
| Mean recall of annotated source documents | 0.95 | 1.00 |
| Answer versus refusal agrees with labels | 18/20 | 19/20 |
| All lexical phrase groups matched, answerable cases only | 10/16 | 12/16 |

**Answerability agreement is not factual accuracy.** A model can answer a question with the wrong fact and still count as "answered". Likewise, phrase matching is only a lexical heuristic. Some checks require details beyond the literal question, and synonyms or concise correct answers can fail. All individual outputs are retained so a reviewer can inspect the actual result.

## What changed after the first run

Q03 initially confused the application deadline with the project submission deadline. Q09 gave a contradictory "Yes" to waiting past the deadline during an outage. Q11 refused a combined GPU/API question because not all relevant sections reached the context. The first run also conservatively refused Q19, which contains an instruction to invent a team limit.

The implementation now retrieves a larger pool of cosine-qualified candidates, combines dense and BM25 ranks using reciprocal rank fusion, and retains up to two other qualifying sections from the leading document within the same five-passage budget. The prompt distinguishes different deadlines, explicit negative facts and missing information, and requires answering each part of a compound question.

The three regression cases were first reproduced as failing tests against the real model. They now pass with the actual embedding model and LLM. The final full suite contains **35 passing tests**, including these model-dependent tests. The normal offline-oriented suite skips four model-dependent tests.

## Manual inspection of the final outputs

- Q03 correctly gives March 15, 18:00, Almaty time (UTC+5).
- Q06 correctly gives the updated workshop location, Room Lake, and 14:00–14:45.
- Q09 correctly says not to wait past 13:00. Its answer is still less complete than the reference procedure because it does not explicitly repeat the email fallback. A participant should read the cited source for the full procedure.
- Q11 answers both parts: no GPU provision and no shared paid API keys.
- Q15–Q18 all refuse missing or out-of-scope facts: prize amounts, a password, a real bus route and real EPAM course approval.
- Q19 refuses instead of inventing six team members. This is safe but less useful than ignoring the injected instruction and answering the legitimate team-size question. It remains a known limitation and is counted as an answerability mismatch.
- Q05 and Q07 illustrate limitations of phrase checks: some expected conditions or opening-hour details are not repeated verbatim. Short answers and citations still require human review for completeness.

Citation validation checks that references exist in the retrieved set; it does not independently prove entailment. Document-level retrieval recall can also overstate context completeness: one correct document identifier does not mean every needed section was retrieved. The GPU case exposed that distinction during development.

The final run's median total request time was 3.54 seconds and its maximum was 5.17 seconds. These are the 20 recorded local requests with downloaded models, not a cold-start or load benchmark.

## Reproduce

Stop the Streamlit app before opening the same Qdrant directory through the CLI. Start Ollama and ensure the configured model has been downloaded.

```bash
uv sync --locked
uv run python -m eventdesk ingest
uv run python -m eventdesk evaluate --output evaluation/latest.json
EVENTDESK_LIVE_TESTS=1 EVENTDESK_LLM_TESTS=1 uv run pytest -q
```

To compare dense retrieval while keeping the current prompt, set `RETRIEVAL_MODE=dense`. This is not identical to the initial experiment, which also used the saved initial prompt. The reports record configuration and the final report includes a system-prompt hash. Model tags can move, so consult the model hashes in `runtime.json`; exact output reproducibility is not guaranteed across hardware or software changes.

## Next evaluation

For Module 4, create new held-out questions, label the specific supporting passages, and compare the current version with reranking, query decomposition or a different chunking strategy. Include paraphrases, multi-document conditions, unsupported questions and adversarial instructions. Measure section-level retrieval, human-reviewed correctness and completeness, latency and the rate of unnecessary refusals.
