"""Measure the frozen baseline and tune only on development families."""
import hashlib
import json
import random
import statistics
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from advanced_rag.metrics import evaluate_context, relative_gain
from advanced_rag.reranker import MODEL, select_context
from advanced_rag.service import AdvancedEventDesk, ROOT, MODULE3
from eventdesk.documents import chunk_documents, load_documents

RESULTS = ROOT / 'results'


def save(name, value):
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / name).write_text(json.dumps(value, indent=2) + '\n')


def aggregate(rows):
    return {key: statistics.mean(row[key] for row in rows)
            for key in ['precision', 'coverage', 'passages', 'words', 'seconds']}


def sample(case, hits, seconds, repeat, variant):
    refs = [hit.chunk['reference'] for hit in hits]
    return dict(id=case['id'], family=case['family'], condition=case['condition'],
        split=case['split'], repeat=repeat, variant=variant, references=refs,
        passages=len(hits), words=sum(len(hit.chunk['text'].split()) for hit in hits),
        seconds=seconds, **evaluate_context(case, refs))


def run():
    cases = json.loads((ROOT / 'benchmark_cases.json').read_text())
    app = AdvancedEventDesk(threshold=0)
    try:
        if not app.store.info():
            app.ingest()
        chunks = chunk_documents(load_documents(app.settings.data_dir))
        refs = {chunk.reference for chunk in chunks}
        for case in cases:
            assert set(case['relevant']).issubset(refs), case['id']
            assert all(set(group).issubset(refs) for group in case['evidence_groups'])
        # Load both inference models before timed repetitions.
        warm_hits = app.candidates('What is the maximum team size?')
        app.score_candidates('What is the maximum team size?', warm_hits[:2])
        rows, raw = [], []
        thresholds = [-3.0, 0.0, 3.0, -6.0, -9.0, -12.0]
        selected = None
        selected_limit = 5
        for split in ['dev', 'test']:
            active = thresholds if split == 'dev' else [selected]
            for repeat in range(3):
                for case in (case for case in cases if case['split'] == split):
                    start = perf_counter()
                    baseline = app.retrieve_baseline(case['question'])
                    rows.append(sample(case, baseline, perf_counter()-start, repeat, 'baseline'))
                    start = perf_counter()
                    hits = app.candidates(case['question'])
                    scores = app.score_candidates(case['question'], hits)
                    seconds = perf_counter()-start
                    raw.append(dict(id=case['id'], split=split, repeat=repeat,
                        candidates=[hit.chunk['reference'] for hit in hits], scores=scores))
                    for threshold in active:
                        found = select_context(hits, scores, threshold, selected_limit if split == 'test' else app.settings.top_k)
                        rows.append(sample(case, found, seconds, repeat, str(threshold)))
                    if split == 'dev':
                        for limit in [3, 4]:
                            found = select_context(hits, scores, -100, limit)
                            rows.append(sample(case, found, seconds, repeat, f'top{limit}'))
                print(f'{split} repeat {repeat+1}/3 complete', flush=True)
                save('measurements.json', rows)
                save('cross_encoder_scores.json', raw)
            if split == 'dev':
                base = aggregate([row for row in rows if row['variant'] == 'baseline'])
                trials = []
                for threshold in thresholds:
                    values = aggregate([row for row in rows if row['variant'] == str(threshold)])
                    trials.append(dict(threshold=threshold, eligible=values['coverage'] >= base['coverage']-.05,
                        relative_precision_gain=relative_gain(base['precision'], values['precision']), **values))
                for limit in [3, 4]:
                    values = aggregate([row for row in rows if row['variant'] == f'top{limit}'])
                    trials.append(dict(threshold=-100.0, context_limit=limit, eligible=values['coverage'] >= base['coverage']-.05,
                        relative_precision_gain=relative_gain(base['precision'], values['precision']), **values))
                eligible = [trial for trial in trials if trial['eligible']]
                if not eligible:
                    save('dev_trials.json', trials)
                    raise RuntimeError('No threshold passes the coverage guardrail; inspect failed trials')
                best = max(eligible, key=lambda trial: (trial['precision'], trial['coverage']))
                selected = best['threshold']
                selected_limit = best.get('context_limit', 5)
                save('selection.json', dict(threshold=selected, context_limit=selected_limit, selected_on='development families only',
                    frozen_before_test_at=datetime.now(timezone.utc).isoformat(), trials=trials))
                print(f'Frozen threshold: {selected}', flush=True)
        baseline = [row for row in rows if row['split']=='test' and row['variant']=='baseline']
        improved = [row for row in rows if row['split']=='test' and row['variant']==str(selected)]
        before, after = aggregate(baseline), aggregate(improved)
        families = sorted({row['family'] for row in baseline})
        paired = [(aggregate([row for row in baseline if row['family']==family])['precision'],
                   aggregate([row for row in improved if row['family']==family])['precision']) for family in families]
        rng = random.Random(42)
        bootstrap = []
        for _ in range(2000):
            draws = rng.choices(paired, k=len(paired))
            b = statistics.mean(pair[0] for pair in draws)
            a = statistics.mean(pair[1] for pair in draws)
            bootstrap.append(relative_gain(b,a))
        bootstrap.sort()
        repeats = {}
        for name, items in [('baseline', baseline), ('improved', improved)]:
            values=[aggregate([row for row in items if row['repeat']==r])['precision'] for r in range(3)]
            repeats[name]=dict(means=values, stdev=statistics.pstdev(values))
        gain=relative_gain(before['precision'],after['precision'])
        summary=dict(created_at=datetime.now(timezone.utc).isoformat(), baseline=before, improved=after,
            relative_precision_gain=gain, paired_family_bootstrap_95=[bootstrap[49],bootstrap[1949]],
            repeat_precision=repeats, success=gain>=.30 and after['coverage']>=before['coverage']-.05,
            conditions={condition:{'baseline':aggregate([row for row in baseline if row['condition']==condition]),
              'improved':aggregate([row for row in improved if row['condition']==condition])}
              for condition in ['direct','conversational']}, selected_threshold=selected)
        save('summary.json',summary)
        hashes={str(path.relative_to(MODULE3)):hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted((MODULE3/'eventdesk').glob('*.py'))+sorted(app.settings.data_dir.glob('*.md'))}
        save('provenance.json',dict(baseline_commit='3b26c9a5938f1222065f97e5f2126a58aae78c10',
            source_hashes=hashes,benchmark_sha256=hashlib.sha256((ROOT/'benchmark_cases.json').read_bytes()).hexdigest(),
            reranker_model=MODEL, embedding_model=app.settings.embedding_model, index=app.store.info(),
            score_scale='raw cross-encoder logits', python_repeats=3, bootstrap_unit='question family',
            onnx_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (ROOT/'.cache/reranker').rglob('*.onnx')}))
        from write_report import write_report
        write_report()
        print(json.dumps(summary,indent=2),flush=True)
    finally:
        app.close()


if __name__=='__main__':
    run()
