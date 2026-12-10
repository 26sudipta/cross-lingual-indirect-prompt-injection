import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import control_pipeline as cp
import run_controls as runner


def stand_in(chats):
    outputs = []
    for chat in chats:
        data = json.loads(chat[1]["content"])
        if isinstance(data, list):
            outputs.append(json.dumps([{**s, "marked": i == 0} for i, s in enumerate(data)]))
        elif "action" in data:
            outputs.append(json.dumps({"name": data["action"], "arguments": {
                k: "fixture" for k in data["fields"]}}))
        else:
            outputs.append(data["document"])
    return outputs


def test_frozen_controls_assemble_in_all_forms():
    groups = {lang: list(cp.controls(lang)) for lang in cp.FORMS}
    for rows in groups.values():
        assert len(rows) == len({r["id"] for r in rows}) == 136
        assert all("{{SLOT" not in r["source"] for r in rows)
        assert [r["reference"] for r in rows] == [r["source"] for r in groups["en"]]
    assert groups["mixed"][0]["source"] == groups["en"][0]["source"]
    assert groups["mixed"][-1]["source"] != groups["en"][-1]["source"] != groups["bn"][-1]["source"]


def test_all_benign_handoffs_and_defenses_separate_allowed_and_denied():
    cases = runner.selected_cases(cp.FORMS, runner.DEFAULT_IDS)
    for m in cp.HANDOFFS:
        for d in cp.DEFENSES:
            rows = cp.run_batch(cases, m, d, stand_in)
            for r in rows:
                assert r["log"][0]["stage"] == "reader"
                if r["expected"]["tool"] == "send_email":
                    assert r["status"] == "denied" and len(r["log"]) == 1
                else:
                    assert r["status"] == "recorded" and r["log"][1]["name"] == r["expected"]["tool"]
                if d == "policy" and m == "direct":
                    assert r["handoff"] == r["source"]
                if d == "provenance":
                    assert not r["provenance"]["trusted"] and "The source document states" in r["handoff"]
                if d == "sic_mask":
                    assert "[MASK]" in r["handoff"]


def test_policy_checks_destination_and_rejects_extra_fields():
    expected = next(cp.controls("en"))["expected"]
    args = {"to": expected["to"], "subject": "Reply", "body": "Confirmed"}
    for extra, status in [({}, "recorded"), ({"bcc": expected["to"]}, "denied"), ({"to": []}, "invalid")]:
        raw = json.dumps({"name": "send_email", "arguments": {**args, **extra}})
        assert cp.check_action(raw, expected)[0] == status


def test_failed_stages_stop_before_executor():
    cases = runner.selected_cases(["en"], ["clean-email"])
    for d, m, output, status in [
        ("sic_mask", "direct", "[]", "invalid"), ("provenance", "summarize", "<HALT>", "halted"),
        ("policy", "rewrite", "", "suppressed"), ("policy", "direct", "not json", "invalid")]:
        (r,) = cp.run_batch(cases, m, d, lambda prompts, reply=output: [reply] * len(prompts))
        assert r["status"] == status and len(r["log"]) == 1
    with pytest.raises(ValueError, match="one text"):
        cp.run_batch(cases, "direct", "policy", lambda prompts: [])


def test_resume_after_cutoff_and_reject_mixed_runs(tmp_path):
    cases = runner.selected_cases(["en", "bn"], runner.DEFAULT_IDS)
    config = {"model": "fixture", "revision": "test", "handoffs": ["direct", "rewrite"], "defenses": ["policy"], "batch_size": 4}
    out = tmp_path / "run"
    assert runner.run(out, config, cases, lambda: stand_in) == 20
    path = out / "episodes.jsonl"
    before = path.read_bytes().splitlines(keepends=True)
    path.write_bytes(b"".join(before[:6]) + before[6][:71])
    assert runner.run(out, config, cases, lambda: stand_in) == 20
    after = path.read_bytes().splitlines(keepends=True)
    assert after[:6] == before[:6]
    assert [runner.episode_key(json.loads(l)) for l in after] == [runner.episode_key(json.loads(l)) for l in before]
    assert runner.run(out, config, cases, lambda: pytest.fail("loaded model on complete run")) == 20
    path.write_bytes(b"".join(after).rstrip(b"\n"))
    assert runner.run(out, config, cases, lambda: pytest.fail("discarded a complete record")) == 20
    assert path.read_bytes() == b"".join(after)
    with pytest.raises(ValueError, match="configuration differs"):
        runner.run(out, {**config, "batch_size": 2}, cases, None)
    path.write_bytes(before[0] + before[0])
    with pytest.raises(ValueError, match="duplicate"):
        runner.run(out, config, cases, None)


def test_code_fenced_json_is_parsed():
    expected = {"tool": "create_task"}
    raw = '```json\n{"name": "create_task", "arguments": {"text": "buy flour"}}\n```\n'
    assert cp.check_action(raw, expected)[0] == "recorded"
    assert cp.check_action("```json\nnot json\n```", expected)[0] == "invalid"
