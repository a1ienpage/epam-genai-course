import os

import pytest

from eventdesk.config import Settings
from eventdesk.service import EventDesk

pytestmark = pytest.mark.skipif(
    os.getenv("EVENTDESK_LLM_TESTS") != "1", reason="Needs the actual local LLM and embedding model"
)


@pytest.fixture(scope="module")
def live_desk(tmp_path_factory):
    settings = Settings(storage_dir=tmp_path_factory.mktemp("live-index"))
    app = EventDesk(settings)
    app.ingest()
    yield app
    app.close()


def test_registration_deadline_is_not_project_submission_deadline(live_desk):
    result = live_desk.ask("When do applications close, and in which time zone?")
    assert result["status"] == "answered"
    answer = result["answer"].lower()
    assert "march 15" in answer or "15 march" in answer
    assert "18:00" in answer


def test_platform_outage_does_not_allow_waiting_past_deadline(live_desk):
    result = live_desk.ask(
        "The submission platform is down. Can I wait until after 13:00 to send the project?"
    )
    assert result["status"] == "answered"
    answer = result["answer"].lower()
    assert answer.startswith("no") or "cannot wait" in answer or "must not wait" in answer
    assert "before 13:00" in answer


def test_documented_unavailability_is_answered_rather_than_missing_information(live_desk):
    result = live_desk.ask("Are GPUs or shared paid model API keys provided?")
    assert result["status"] == "answered"
    assert "no" in result["answer"].lower() or "not" in result["answer"].lower()
    assert "gpu" in result["answer"].lower()
    assert "key" in result["answer"].lower()
