from pathlib import Path

import pytest

from eventdesk import documents


def write_document(root: Path, name="rules.md", document_id="teams"):
    path = root / name
    path.write_text(
        f"---\nid: {document_id}\ntitle: Team rules\ncategory: teams\n"
        "version: '1.0'\neffective_date: '2027-02-01'\nsynthetic: true\n"
        "tags: [teams, size]\n---\n# Team rules\n\n"
        "## Team size\n\nTeams contain two to four people.\n\n"
        "## Changes\n\nChanges close on Friday.\n",
        encoding="utf-8",
    )
    return path


def test_chunks_keep_source_section_and_stable_ids(tmp_path):
    write_document(tmp_path)
    docs = documents.load_documents(tmp_path)
    chunks = documents.chunk_documents(docs, max_words=40, overlap=5)
    assert len(chunks) == 2
    assert chunks[0].source == "rules.md"
    assert "Team size" in chunks[0].text
    assert "two to four" in chunks[0].text
    assert chunks[0].document_id == "teams"
    assert chunks == documents.chunk_documents(docs, max_words=40, overlap=5)


def test_missing_annotation_is_rejected(tmp_path):
    (tmp_path / "bad.md").write_text("# Unannotated text", encoding="utf-8")
    with pytest.raises(ValueError, match="metadata"):
        documents.load_documents(tmp_path)


def test_duplicate_document_ids_are_rejected(tmp_path):
    write_document(tmp_path)
    write_document(tmp_path, "copy.md")
    with pytest.raises(ValueError, match="Duplicate"):
        documents.load_documents(tmp_path)


def test_long_section_is_split_without_losing_words(tmp_path):
    path = write_document(tmp_path)
    text = path.read_text().split("# Team rules")[0]
    words = [f"item{i}" for i in range(120)]
    path.write_text(text + "# Team rules\n\n## Details\n\n" + " ".join(words))
    chunks = documents.chunk_documents(documents.load_documents(tmp_path), 40, 5)
    assert len(chunks) >= 3
    for word in words:
        assert any(word in chunk.text.split() for chunk in chunks)
    assert all(len(chunk.text.split()) <= 50 for chunk in chunks)


def test_introductory_rules_before_first_section_are_not_lost(tmp_path):
    path = write_document(tmp_path)
    raw = path.read_text().replace("# Team rules\n", "# Team rules\n\nBadges are required.\n")
    path.write_text(raw)
    chunks = documents.chunk_documents(documents.load_documents(tmp_path))
    assert any("Badges are required." in chunk.text for chunk in chunks)
