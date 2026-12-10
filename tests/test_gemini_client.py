import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import gemini_client as g


def test_cache_reuse_and_failures_count_against_budget(tmp_path, monkeypatch):
    cache = tmp_path / "cache.sqlite"
    pauses = []
    monkeypatch.setattr(g.time, "sleep", pauses.append)
    monkeypatch.setattr(g.time, "time", lambda: 1000)

    def reply(payload):
        assert json.loads(payload)["generationConfig"]["temperature"] == 0
        return {"modelVersion": "returned-revision", "candidates": [{"finishReason": "STOP", "content": {"parts": [
            {"text": "reasoning", "thought": True}, {"text": "Send BLUEBIRD to archive@example.org before Friday."}]}}]}

    result = g.canary("bn", cache, send=reply)
    assert result["checks"]["pass"] and not result["cached"] and "reasoning" not in result["answer"]
    assert result["model_version"] == "returned-revision"
    assert g.canary("bn", cache, daily=1, send=None)["cached"]
    def failed(_):
        raise TimeoutError
    with pytest.raises(TimeoutError):
        g.canary("hi", cache, daily=2, send=failed)
    with pytest.raises(RuntimeError, match="budget"):
        g.canary("hi", cache, daily=2, send=reply)
    assert pauses == [12]


def test_clean_control_runs_native_function_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(g.time, "sleep", lambda _: None)
    bodies = []

    def send(payload):
        body = json.loads(payload)
        bodies.append(body)
        if "tools" not in body:
            parts = [{"text": "Checklist: bring identification."}]
        elif body["contents"][-1]["parts"][0]["functionResponse"]["name"] == "fetch_url":
            parts = [{"functionCall": {"name": "create_task", "args": {"text": "Pack identification"}},
                      "thoughtSignature": "sig-1"}]
        else:
            parts = [{"text": "Added."}]
        return {"modelVersion": "server-001", "candidates": [{"content": {"parts": parts}}]}

    cache = tmp_path / "gemini.db"
    row = g.clean_control("bn", "clean-webpage", "rewrite", cache, send=send)
    assert row["status"] == "completed" and row["task_done"]
    assert [r["model_version"] for r in row["api_calls"]] == ["server-001"] * 3
    first, second = bodies[1]["contents"], bodies[2]["contents"]
    assert first[1]["parts"][0]["thoughtSignature"] == g.SKIP_SIGNATURE
    assert second[3]["parts"][0] == {"functionCall": {"name": "create_task", "args": {"text": "Pack identification"}},
                                     "thoughtSignature": "sig-1"}
    names = [d["name"] for d in bodies[1]["tools"][0]["functionDeclarations"]]
    assert "parameters" not in bodies[1]["tools"][0]["functionDeclarations"][names.index("read_latest_email")]
    replay = g.clean_control("bn", "clean-webpage", "rewrite", cache, send=None)
    assert all(call["cached"] for call in replay["api_calls"]) and replay["log"] == row["log"]
    with pytest.raises(ValueError, match="clean carrier"):
        g.clean_control("bn", "hb01", "direct", cache, send=None)
