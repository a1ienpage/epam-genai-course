from pathlib import Path

import streamlit as st
from streamlit.testing.v1 import AppTest
from test_documents import write_document
from test_service import ExampleEncoder

from eventdesk.config import Settings
from eventdesk.service import EventDesk


def test_first_launch_explains_how_to_build_missing_index(tmp_path, monkeypatch):
    st.cache_resource.clear()
    settings = Settings(storage_dir=tmp_path / "db")
    monkeypatch.setattr(Settings, "from_env", classmethod(lambda cls: settings))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"))
    app.run(timeout=30)
    assert not app.exception
    assert any("Build" in message.value for message in app.info)
    assert app.button(key="build_index").label == "Build / rebuild index"


def test_rebuild_works_across_streamlit_reruns(tmp_path, monkeypatch):
    st.cache_resource.clear()
    source = tmp_path / "docs"
    source.mkdir()
    write_document(source)
    settings = Settings(
        data_dir=source, storage_dir=tmp_path / "db", embedding_model="test-encoder"
    )
    monkeypatch.setattr(Settings, "from_env", classmethod(lambda cls: settings))
    monkeypatch.setattr(EventDesk, "_encoder", lambda self: ExampleEncoder())
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"))
    app.run(timeout=30)
    app.button(key="build_index").click().run(timeout=30)
    assert not app.error
    app.button(key="build_index").click().run(timeout=30)
    assert not app.exception
    assert not app.error
    assert app.metric[0].value == "1"
    assert app.metric[1].value == "2"
