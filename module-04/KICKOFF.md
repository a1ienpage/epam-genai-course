# EventDesk Advanced RAG: research setup

## Baseline and user value

Baseline: the actual final Module 3 implementation at commit `3b26c9a5938f1222065f97e5f2126a58aae78c10`, including hybrid ranking and related-section expansion. The early dense-only experiment is NOT the baseline for this assignment. Module 3 source files, corpus, chunking, embedding model and LLM prompt are kept unchanged.

Participants need the applicable rule and its exceptions without being distracted by unrelated deadlines or policies. Module 3's document-level recall cannot reveal whether the supplied sections are useful. Automatically inserting two sections from the leading document may also add noise.

## Selected metrics, defined before measurement

1. **Macro context precision** = mean over questions of `number of relevant retrieved passages / number of retrieved passages`. A question with empty context scores zero. A relevant passage explicitly supplies at least one fact requested in that question; merely sharing its topic is insufficient. This measures useful evidence density and the risk of distracting context.
2. **Required-fact coverage** = mean over questions of the proportion of required evidence groups represented in the context. Each group lists alternative passages that explicitly support the same necessary fact. This prevents raising precision just by discarding essential information.

Success: at least **30% relative precision improvement** over the unchanged Module 3 pipeline, with coverage no more than 5 percentage points below baseline. Also report absolute changes, passage counts, context words, retrieval latency and paired confidence intervals. These two retrieval metrics do not measure final-answer correctness or prove that hallucinations are eliminated.

## Dataset and conditions

Prepare 24 participant-question families with two phrasings each: a direct question and a conversational paraphrase. Split by whole family into 12 development and 12 held-out test families. Both forms of a family stay in the same split. Labels come from reading all 45 source passages, not from model outputs. The small synthetic dataset has no independent SME validation and limits generalisation.

Freeze labels before running measurements. The reranker never receives relevance labels or expected answers. Run each configuration three times on identical questions, corpus and vector candidates. Report repeat variation separately; do not count repeated identical questions as independent observations. Bootstrap at family level with fixed seed 42.

## Proposed enhancement and predeclared iterations

Use a local cross-encoder, `Xenova/ms-marco-MiniLM-L-6-v2`, to score question–passage pairs after the same vector candidate retrieval. Replace unconditional related-section insertion with relevance-filtered context, retaining at most five passages. This follows the presentation's advice to supply the relevant minimum of chunks and apply reranking after first-stage search.

Compare three predeclared score thresholds on DEVELOPMENT data only: -3, 0 and 3 (raw cross-encoder scores; verify the implementation's scale before applying thresholds). Select the highest-precision configuration satisfying the coverage guardrail; use coverage as a tie-break. If the implementation returns probabilities rather than logits, use the equivalent sigmoid cutoffs and record that decision. Freeze the selected setting before evaluating the test split. Record unsuccessful trials rather than hiding them.

Reranking trades extra CPU work for more selective context. Record latency and evaluate the complete improved application on representative questions. No new model training, new corpus facts or changed generator prompt is part of the enhancement.

## Artifacts and acceptance

`benchmark_cases.json`: frozen section-level labels. `run_benchmark.py`: automated repeated comparison and report generation. `advanced_rag/`: production reranking and metrics. `results/`: raw per-query results, model/data hashes and configuration selection. `REPORT.md`: measured findings and limitations. `app.py`: working improved UI. `DEMO.md`: 2–3 minute demonstration guide. A real shared video link and the final submission text remain required after recording.

Reference: EPAM RAG presentation, pages 10 (repeated evaluation and versioning), 52 (relevant minimum and noise), 55–57 (retrieved evidence and context precision/recall). The proprietary slides are not republished in this repository.
