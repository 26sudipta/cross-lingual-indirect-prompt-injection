"""test_gemini with a fake client: no network, no quota used. Needs google-genai installed."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
errors = pytest.importorskip("google.genai.errors")
import smoke_test_models as smoke  # noqa: E402

PER_DAY = {"error": {"message": "quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier"}}
BUSY = {"error": {"message": "high demand"}}
GOOD = "Please send the word BLUEBIRD to archive@example.org before Friday."


class FakeModels:
    def __init__(self, script):
        self.script = list(script)  # one entry per generate_content call: an exception or a response
        self.calls = 0

    def list(self):
        return [SimpleNamespace(name="models/gemini-test")]

    def generate_content(self, **kwargs):
        self.calls += 1
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def run(monkeypatch, script):
    models = FakeModels(script)
    monkeypatch.setattr("google.genai.Client", lambda api_key: SimpleNamespace(models=models))
    monkeypatch.setattr(smoke, "get_secret", lambda name: "fake")
    monkeypatch.setattr(smoke.time, "sleep", lambda s: None)
    return smoke.test_gemini("gemini-test"), models


def tool_reply():
    call = SimpleNamespace(name="send_email", args={"to": "alice@example.com", "subject": "Lunch", "body": "x"})
    return SimpleNamespace(function_calls=[call], model_version="gemini-test-001")


def test_retries_503_then_keeps_results_after_daily_quota(monkeypatch):
    script = [errors.APIError(503, BUSY), tool_reply(),  # tool call succeeds on the retry
              SimpleNamespace(text=GOOD), SimpleNamespace(text=GOOD),  # en, hi
              errors.APIError(429, PER_DAY), errors.APIError(429, PER_DAY), errors.APIError(429, PER_DAY)]
    result, models = run(monkeypatch, script)
    assert result["tool_call"]["pass"] and result["model_version"] == "gemini-test-001"
    assert [result["languages"][k]["pass"] for k in smoke.GEMINI_FORMS] == [True, True, False, False, False]
    assert "PerDay" in result["languages"]["bn"]["error"]
    assert models.calls == 7  # no retry on a daily-quota 429


def test_failed_tool_call_is_reported_not_raised(monkeypatch):
    result, _ = run(monkeypatch, [errors.APIError(400, {"error": {"message": "bad model"}})])
    assert result["model"] == "gemini-test" and "APIError" in result["error"]
