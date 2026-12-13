import json

import httpx
import pytest

from eventdesk.llm import LLMClient, parse_answer


def test_ollama_receives_question_and_sources_and_returns_answer():
    def respond(request):
        payload = json.loads(request.content)
        assert request.url.path == "/api/chat"
        assert payload["stream"] is False
        assert "How many members?" in payload["messages"][1]["content"]
        assert "two to four" in payload["messages"][1]["content"]
        assert payload["format"]["type"] == "object"
        return httpx.Response(
            200,
            json={
                "done": True,
                "message": {
                    "content": json.dumps(
                        {
                            "answerable": True,
                            "answer": "Two to four members.",
                            "citations": ["teams:1"],
                        }
                    )
                },
            },
        )

    http = httpx.Client(transport=httpx.MockTransport(respond))
    client = LLMClient("ollama", "http://localhost:11434", "test-model", http=http)
    answer = client.answer(
        "How many members?",
        [
            {
                "reference": "teams:1",
                "text": "Teams have two to four members.",
            }
        ],
    )
    assert answer.answerable
    assert answer.citations == ["teams:1"]
    assert answer.answer == "Two to four members."


@pytest.mark.parametrize(
    "response",
    [
        '{"answerable":true,"answer":"Five.","citations":["made-up:1"]}',
        '{"answerable":true,"answer":"Five.","citations":[]}',
        "Not valid JSON",
        '{"answerable":"false","answer":"Five.","citations":["teams:1"]}',
    ],
)
def test_unverified_or_malformed_model_answer_is_rejected(response):
    with pytest.raises(ValueError):
        parse_answer(response, {"teams:1"})


def test_llm_refusal_has_no_citations():
    result = parse_answer(
        '{"answerable":false,"answer":"Not documented.","citations":[]}', {"teams:1"}
    )
    assert not result.answerable
    assert result.citations == []


def test_truncated_generation_is_not_presented_as_complete():
    http = httpx.Client(
        transport=httpx.MockTransport(
            lambda _: httpx.Response(
                200, json={"done": True, "done_reason": "length", "message": {"content": "{}"}}
            )
        )
    )
    client = LLMClient("ollama", "http://localhost:11434", "test", http=http)
    with pytest.raises(RuntimeError, match="truncated"):
        client.answer("Question", [])


def test_non_object_provider_response_is_rejected_cleanly():
    http = httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=["unexpected"]))
    )
    client = LLMClient("ollama", "http://localhost:11434", "test", http=http)
    with pytest.raises(ValueError, match="invalid"):
        client.answer("Question", [])


@pytest.mark.parametrize(
    "provider,base_url,expected_path",
    [
        ("openai", "http://localhost:9000/v1", "/v1/chat/completions"),
        ("dial", "https://example.invalid", "/openai/deployments/test/chat/completions"),
    ],
)
def test_remote_provider_request_format(provider, base_url, expected_path):
    def respond(request):
        assert request.url.path == expected_path
        if provider == "dial":
            assert request.headers["api-key"] == "placeholder"
        else:
            assert request.headers["authorization"] == "Bearer placeholder"
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {
                                    "answerable": True,
                                    "answer": "Two to four.",
                                    "citations": ["teams:1"],
                                }
                            )
                        },
                    }
                ]
            },
        )

    client = LLMClient(
        provider,
        base_url,
        "test",
        "placeholder",
        http=httpx.Client(transport=httpx.MockTransport(respond)),
    )
    assert client.answer(
        "Team size?", [{"reference": "teams:1", "text": "Two to four."}]
    ).answerable
