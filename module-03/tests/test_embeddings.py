import os

import numpy as np
import pytest

from eventdesk.embeddings import Embeddings


@pytest.mark.skipif(
    os.getenv("EVENTDESK_LIVE_TESTS") != "1", reason="Needs downloaded embedding model"
)
def test_real_embeddings_rank_related_text_above_unrelated_text(tmp_path):
    from eventdesk.config import Settings

    encoder = Embeddings("BAAI/bge-small-en-v1.5", Settings().cache_dir)
    vectors = np.array(
        encoder.passages(
            [
                "Teams must contain two to four accepted student participants.",
                "Rain and cold temperatures are expected tomorrow.",
            ]
        )
    )
    query = np.array(encoder.query("How many people can join a team?"))
    assert vectors.shape == (2, 384)
    assert np.isfinite(vectors).all()
    assert np.dot(query, vectors[0]) > np.dot(query, vectors[1])


def test_empty_passage_batch_does_not_load_a_model(tmp_path):
    encoder = Embeddings("not-a-real-model", tmp_path)
    assert encoder.passages([]) == []
