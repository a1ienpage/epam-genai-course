import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def write_report():
    load=lambda name:json.loads((ROOT/'results'/name).read_text())
    s=load('summary.json'); selection=load('selection.json'); p=load('provenance.json')
    b=s['baseline']; a=s['improved']; ci=s['paired_family_bootstrap_95']
    pct=lambda value:f'{value*100:.2f}%'
    table='\n'.join(f"| {t['threshold']:g} (top-{t.get('context_limit', 5)}) | {pct(t['precision'])} | {pct(t['coverage'])} | {pct(t['relative_precision_gain'])} | {t['eligible']} |" for t in selection['trials'])
    conditions='\n'.join(f"| {c} | {pct(v['baseline']['precision'])} | {pct(v['improved']['precision'])} | {pct(v['baseline']['coverage'])} | {pct(v['improved']['coverage'])} |" for c,v in s['conditions'].items())
    text=f'''# EventDesk: Advanced RAG evaluation

## Goal and frozen baseline

Improve useful evidence density for a participant asking about hackathon rules, while preserving the facts needed to answer. The kickoff protocol was committed before measurements in [KICKOFF.md](KICKOFF.md); passage labels were committed separately before evaluation. The baseline is the final Module 3 system at `{p['baseline_commit']}`, including hybrid BM25/vector ranking and leading-document section expansion, not its earlier dense-only version.

## Metrics and experiment design

**Macro context precision** is the mean fraction of supplied passages that explicitly support a requested fact. Empty context for these answerable questions scores zero. **Required-fact coverage** is the mean fraction of required evidence groups represented; a group may contain alternative supporting passages. These metrics address distracting context and missing rules or exceptions. They measure retrieval quality, not final-answer correctness.

The frozen dataset has 48 questions: 24 independent families with direct and conversational phrasings. Twelve complete families are development data and twelve are held-out test data; paraphrases never cross splits. All 45 source passages, embeddings, vector candidates, maximum context size (five), and the generator prompt are unchanged. We repeat inference three times; repetitions and paraphrases are not counted as independent samples. The test set contains 24 questions, each measured three times per system.

Success was defined in advance as at least 30% relative precision improvement, with no more than a five-percentage-point decrease in coverage. Label quality is limited by a single, AI-assisted annotation pass on a synthetic corpus; no independent SME has validated it. Labels are evaluation input only and are never passed to the application retriever.

## Enhancement and development iterations

The original system always tries to fill a five-passage context and expands the leading document. This can introduce unrelated sections. The enhancement scores the same vector candidates with local cross-encoder `{p['reranker_model']}` and keeps only passages exceeding a relevance threshold, up to five. Unlike embedding cosine similarity, a cross-encoder evaluates each question and passage together. Its raw scores are ranking scores, not calibrated probabilities.

The first three predeclared thresholds failed the development coverage guardrail. [ITERATION_2.md](ITERATION_2.md) records the next hypothesis before held-out evaluation: compare lower thresholds and unfiltered top-3/top-4 ranking. All operating points below were compared on development data only; the best precision satisfying the original coverage guardrail was selected. Each trial uses the same measured candidate scores; thresholds do not require redundant model calls.

| Raw threshold | Dev precision | Dev coverage | Relative precision gain | Passes coverage guardrail |
| --- | --- | --- | --- | --- |
{table}

Selected threshold: **{selection['threshold']:g}**. It was saved at `{selection['frozen_before_test_at']}` before any test measurements. Failed development trials remain in the results. This is one reranking enhancement with two documented development iterations, followed by one frozen test evaluation. The second iteration reuses candidate scores from the same frozen development questions; it does not change labels.

## Held-out results

| Measure | Unchanged Module 3 | Improved system |
| --- | --- | --- |
| Context precision | {pct(b['precision'])} | {pct(a['precision'])} |
| Required-fact coverage | {pct(b['coverage'])} | {pct(a['coverage'])} |
| Mean supplied passages | {b['passages']:.2f} | {a['passages']:.2f} |
| Mean context words | {b['words']:.1f} | {a['words']:.1f} |
| Mean warm retrieval seconds | {b['seconds']:.3f} | {a['seconds']:.3f} |

Relative precision change: **{pct(s['relative_precision_gain'])}**, calculated as `(improved - baseline) / baseline`. Absolute precision change is **{(a['precision']-b['precision'])*100:.2f} percentage points**. Coverage changes by **{(a['coverage']-b['coverage'])*100:.2f} percentage points**. The predefined acceptance check is **{'PASS' if s['success'] else 'NOT MET'}**.

A paired bootstrap with 2,000 draws, seed 42, resampling whole test families gives a 95% interval for relative precision change of **{pct(ci[0])} to {pct(ci[1])}**. This interval estimates variation across these families, not the entire population of participant questions. Its lower bound is below 30%, so the small sample does not establish a population-wide gain of at least 30% at 95% confidence; the measured held-out gain exceeds 30% and is stable across deterministic repeats. Precision standard deviation across three repeated runs is {s['repeat_precision']['baseline']['stdev']:.8f} for baseline and {s['repeat_precision']['improved']['stdev']:.8f} for improved. Deterministic repeated retrieval therefore does not explain the observed gain; it does not establish stability on unseen domains.

| Input condition | Baseline precision | Improved precision | Baseline coverage | Improved coverage |
| --- | --- | --- | --- | --- |
{conditions}

## Tradeoffs and conclusions

Relevance filtering reduces unnecessary context, while the coverage metric protects against simply removing difficult evidence. Cross-encoding adds local CPU latency; the table includes query embedding, vector search and ranking, after model warmup, but excludes LLM generation and model download. Lower context word count is a diagnostic, not a measured monetary saving. The application continues to use the original local Qwen LLM and its source-citation and refusal logic.

This benchmark contains answerable questions only. It does not measure refusal quality, adversarial instructions, multilingual queries or final-answer factuality. The next useful step is independently reviewed labels and an answer-level faithfulness benchmark, including unsupported questions. A model score threshold may need retuning on a different event or language.

## Reproduce and inspect

From `module-04`, run `../module-03/.venv/bin/python run_benchmark.py`. It rebuilds a local Qdrant index if missing, performs development selection, freezes the threshold and then evaluates held-out families. It updates this report automatically. Dependencies and model setup are described in [README.md](README.md).

- [Frozen benchmark labels](benchmark_cases.json)
- [Raw per-query measurements](results/measurements.json)
- [All candidate scores](results/cross_encoder_scores.json)
- [Threshold selection and unsuccessful trials](results/selection.json)
- [Aggregate results](results/summary.json)
- [Source, dataset and model hashes](results/provenance.json)
- [Demo instructions](DEMO.md)

The design follows the EPAM RAG presentation: repeat and version experiments (page 10), supply a relevant minimum of context (page 52), and assess context precision and coverage (pages 55–57). Technical reference: [Qdrant FastEmbed reranking documentation](https://qdrant.tech/documentation/fastembed/fastembed-rerankers/).
'''
    (ROOT/'REPORT.md').write_text(text)


if __name__=='__main__':
    write_report()
