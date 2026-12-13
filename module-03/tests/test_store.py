import pytest
from test_documents import write_document

from eventdesk.documents import chunk_documents, load_documents
from eventdesk.store import VectorStore


def test_vector_search_persists_and_rebuild_removes_old_documents(tmp_path):
    source = tmp_path / "docs"
    source.mkdir()
    write_document(source)
    chunks = chunk_documents(load_documents(source))
    store = VectorStore(tmp_path / "db")
    store.rebuild(chunks, [[1.0, 0.0], [0.0, 1.0]], "test-encoder")
    found = store.search([1.0, 0.0], "test-encoder", limit=1, min_score=0.8)
    assert found[0].chunk["reference"] == "teams:1"
    store.close()
    store = VectorStore(tmp_path / "db")
    assert store.info()["chunks"] == 2
    assert store.search([0.0, 1.0], "test-encoder", 1, 0.8)[0].chunk["section"] == "Changes"
    store.rebuild(chunks[:1], [[1.0, 0.0]], "test-encoder")
    assert store.info()["chunks"] == 1
    assert store.search([0.0, 1.0], "test-encoder", 5, 0.8) == []
    store.close()


def test_wrong_embedding_model_requires_reindex(tmp_path):
    source = tmp_path / "docs"
    source.mkdir()
    write_document(source)
    chunks = chunk_documents(load_documents(source))
    store = VectorStore(tmp_path / "db")
    store.rebuild(chunks, [[1.0, 0.0], [0.0, 1.0]], "first-model")
    with pytest.raises(ValueError, match="embedding model"):
        store.search([1.0, 0.0], "another-model")
    store.close()


def test_invalid_vectors_leave_existing_index_intact(tmp_path):
    source = tmp_path / "docs"
    source.mkdir()
    write_document(source)
    chunks = chunk_documents(load_documents(source))
    store = VectorStore(tmp_path / "db")
    store.rebuild(chunks, [[1.0, 0.0], [0.0, 1.0]], "encoder")
    with pytest.raises(ValueError, match="vectors"):
        store.rebuild(chunks, [[float("nan"), 0.0]], "encoder")
    assert store.info()["chunks"] == 2
    store.close()
