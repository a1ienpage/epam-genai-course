import json
from dataclasses import replace
from pathlib import Path

from . import MODULE3
from .reranker import Reranker, select_context
from eventdesk.config import Settings
from eventdesk.service import EventDesk

ROOT = Path(__file__).resolve().parents[1]


class AdvancedEventDesk(EventDesk):
    def __init__(self, threshold=None, **kwargs):
        config = ROOT / 'results' / 'selection.json'
        if threshold is None:
            if not config.exists():
                raise ValueError('Run run_benchmark.py first to select the threshold')
            threshold = json.loads(config.read_text())['threshold']
        self.context_limit = json.loads(config.read_text()).get('context_limit', 5) if config.exists() else 5
        self.threshold = threshold
        self.reranker = None
        settings = kwargs.pop('settings', replace(Settings.from_env(), storage_dir=ROOT / 'storage'))
        super().__init__(settings, **kwargs)

    def candidates(self, question):
        question = self.validate_question(question)
        self.check_index()
        return self.store.search(self._encoder().query(question),
            self.settings.embedding_model, 50, self.settings.min_score)

    def score_candidates(self, question, hits):
        if self.reranker is None:
            self.reranker = Reranker()
        return self.reranker.score(question, hits)

    def retrieve(self, question):
        hits = self.candidates(question)
        scores = self.score_candidates(question, hits)
        return select_context(hits, scores, self.threshold, self.context_limit)

    def retrieve_baseline(self, question):
        return EventDesk.retrieve(self, question)
