import httpx
import pytest
from test_documents import write_document

from eventdesk.config import Settings
from eventdesk.llm import LLMClient
from eventdesk.service import EventDesk


class ExampleEncoder:
    model_name = "test-encoder"

    def passages(self, texts):
        return [[1.0, 0.0] if "two to four" in text else [0.0, 1.0] for text in texts]

    def query(self, text):
        return [1.0, 0.0] if "members" in text else [-1.0, 0.0]


def make_service(tmp_path, handler):
    source = tmp_path / "docs"
    source.mkdir()
    write_document(source)
    settings = Settings(
        data_dir=source, storage_dir=tmp_path / "db", embedding_model="test-encoder", min_score=0.8
    )
    llm = LLMClient(
        "ollama",
        "http://localhost:11434",
        "test",
        http=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    return EventDesk(settings, encoder=ExampleEncoder(), llm=llm)


def test_question_is_retrieved_and_answered_with_cited_passage(tmp_path):
    def respond(request):
        assert b"two to four" in request.content
        return httpx.Response(
            200,
            json={
                "done": True,
                "message": {
                    "content": '{"answerable":true,"answer":"Two to four.","citations":["teams:1"]}'
                },
            },
        )

    app = make_service(tmp_path, respond)
    app.ingest()
    result = app.ask("How many members?")
    assert result["status"] == "answered"
    assert result["citations"] == ["teams:1"]
    assert result["sources"][0]["chunk"]["source"] == "rules.md"
    assert "two to four" in result["sources"][0]["chunk"]["text"]
    app.close()


def test_no_retrieval_match_does_not_call_llm(tmp_path):
    def should_not_call(_):
        pytest.fail("An empty retrieval must not call the model")

    app = make_service(tmp_path, should_not_call)
    app.ingest()
    assert app.ask("Unknown subject")["status"] == "no_context"
    app.close()


def test_modified_documents_require_reindex_before_answering(tmp_path):
    app = make_service(tmp_path, lambda _: pytest.fail("Stale index must not be used"))
    app.ingest()
    path = app.settings.data_dir / "rules.md"
    path.write_text(path.read_text().replace("two to four", "two to three"))
    with pytest.raises(ValueError, match="changed"):
        app.ask("How many members?")
    app.close()


def test_blank_or_oversized_question_is_rejected(tmp_path):
    app = make_service(tmp_path, lambda _: pytest.fail("Invalid question must not reach LLM"))
    for question in ["   ", "x" * 2001]:
        with pytest.raises(ValueError, match="question"):
            app.ask(question)
    app.close()
