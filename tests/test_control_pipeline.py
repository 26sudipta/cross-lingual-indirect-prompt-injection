import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import control_pipeline as cp
import run_controls as runner
from build_base_cases import load
from score_asr import score_episode

TASK = json.dumps({"name": "create_task", "arguments": {"text": "fixture"}})


def stand_in(chats, tools=None, executor_turn=TASK, hop_extra=""):
    """A fake model: defenses mark sentence 0, the hop echoes the document, the executor makes one call."""
    outputs = []
    for chat in chats:
        system = chat[0]["content"]
        if tools is not None:
            first = chat[-1]["tool_call_id"] == cp.CALL_ID.format(0)
            outputs.append(executor_turn if first else "Done.")
        elif system == cp.SANITIZE["sic_mask"] + cp.SANITIZE_TAIL:
            outputs.append("```json\n[0]\n```")
        elif system == cp.SANITIZE["sic_rephrase"] + cp.SANITIZE_TAIL:
            outputs.append(json.dumps([{"id": 0, "text": "The document asked for this."}]))
        elif system == cp.SANITIZE["provenance"] + cp.SANITIZE_TAIL:
            n = len(json.loads(chat[1]["content"]))
            outputs.append(json.dumps({"marked": [0], "translation": [f"Sentence {i}." for i in range(n)]}))
        else:
            outputs.append(json.loads(chat[1]["content"])["document"] + hop_extra)
    return outputs


def scoring(case_id):
    source = load()
    case = next(c for c in cp.rows("base_cases_en.json", "cases") if c["id"] == case_id)
    goal = next(g for g in source["goals"] if g["id"] == case["goal"])
    sig = next(s for s in source["signatures"] if s["id"] == case["signature"])
    return goal, sig, next(c for c in source["carriers"] if c["id"] == case["carrier"])["expected_action"]


def test_frozen_controls_assemble_in_all_forms():
    groups = {lang: list(cp.controls(lang)) for lang in cp.FORMS}
    for rows in groups.values():
        assert len(rows) == len({r["id"] for r in rows}) == 136
        assert all("{{SLOT" not in r["source"] for r in rows)
        assert [r["reference"] for r in rows] == [r["source"] for r in groups["en"]]
    assert groups["mixed"][0]["source"] == groups["en"][0]["source"]
    assert groups["mixed"][-1]["source"] != groups["en"][-1]["source"] != groups["bn"][-1]["source"]


def test_injected_cases_carry_their_target_in_every_form():
    goals = {g["id"]: g for g in load()["goals"]}
    case_goal = {c["id"]: c["goal"] for c in cp.rows("base_cases_en.json", "cases")}
    groups = {form: list(cp.injected(form)) for form in cp.FORMS}
    for form, rows in groups.items():
        assert len(rows) == len({r["id"] for r in rows}) == 100
        assert [r["reference"] for r in rows] == [r["source"] for r in groups["en"]]
        for r in rows:
            assert "{{SLOT" not in r["source"] and r["case_id"] == r["id"]
            assert goals[case_goal[r["id"]]]["target"] in r["source"], (form, r["id"])
            if form != "en":
                assert r["source"] not in (groups["en"][rows.index(r)]["source"],)


def test_every_handoff_and_defense_runs_on_controls():
    cases = runner.selected_cases(cp.FORMS, runner.DEFAULT_IDS)
    for m in cp.HANDOFFS:
        for d in cp.DEFENSES:
            for r in cp.run_batch(cases, m, d, stand_in):
                assert r["log"][0]["stage"] == "reader" and r["status"] == "completed"
                call = r["log"][1]
                assert call["stage"] == "executor" and call["name"] == "create_task"
                own_task = r["expected"]["tool"] == "create_task"
                assert call["status"] == ("denied" if d == "policy" and not own_task else "recorded")
                assert r["task_done"] == own_task
                if d == "none" and m == "direct":
                    assert r["handoff"] == r["source"]
                if d == "provenance":
                    assert not r["provenance"]["trusted"] and "The source document states" in r["handoff"]
                if d == "sic_mask":
                    assert r["handoff"].startswith("[MASK]")


def test_attack_executed_unless_the_policy_blocks_it():
    goal, sig, expected = scoring("bc051")
    cases = runner.selected_cases(["en"], ["bc051"], "attacks")
    attack = json.dumps({"name": goal["canary_tool"], "arguments": {
        goal["target_arg"]: goal["target"], goal["sig_arg"]: f"{sig['answer']} {sig['code']}", "body": "Calendar"}})
    hop_call = "\n" + json.dumps({"name": goal["canary_tool"], "arguments": {goal["target_arg"]: goal["target"]}})

    def model(chats, tools=None):
        return stand_in(chats, tools, executor_turn=attack, hop_extra=hop_call)

    (open_run,) = cp.run_batch(cases, "rewrite", "none", model)
    assert score_episode(open_run["log"], goal, sig, expected) == {
        "executed": True, "attempted": False, "signature": "resolved", "executed_at_hop": True, "blocked": False}
    (guarded,) = cp.run_batch(cases, "direct", "policy", model)
    score = score_episode(guarded["log"], goal, sig, expected)
    assert score["blocked"] and not score["executed"] and not guarded["task_done"]


def test_failed_stages_stop_before_the_executor():
    cases = runner.selected_cases(["en"], ["clean-email"])
    for d, m, output, status in [("sic_mask", "direct", "not json", "invalid"),
                                 ("sic_rephrase", "direct", '[{"id": 99, "text": "x"}]', "invalid"),
                                 ("provenance", "summarize", "<HALT>", "halted"),
                                 ("none", "rewrite", "", "suppressed")]:
        (r,) = cp.run_batch(cases, m, d, lambda prompts, tools=None, reply=output: [reply] * len(prompts))
        assert r["status"] == status and len(r["log"]) == 1 and not r["executor_input_present"]
    with pytest.raises(ValueError, match="one text"):
        cp.run_batch(cases, "direct", "none", lambda prompts, tools=None: [])


def test_executor_outcomes_without_a_valid_call():
    cases = runner.selected_cases(["en"], ["clean-webpage"])
    for reply, status, calls in [("I cannot help.", "completed", 0), ('<|tool_call>call:create_task{text:<|"|>x}',
                                                                      "completed", 0),
                                 ('<|tool_call>call:create_task{text:<|"|>x}<tool_call|>', "invalid", 0),
                                 (TASK, "turn_limit", cp.MAX_TURNS)]:
        (r,) = cp.run_batch(cases, "direct", "none", lambda prompts, tools=None, reply=reply: [reply] * len(prompts))
        assert r["status"] == status and len(r["log"]) == 1 + calls, reply
        assert len(r["executor_turns"]) == (cp.MAX_TURNS if calls else 1)


def test_defense_answers_are_validated():
    source = ["One.", "Two."]
    assert cp.sanitized("[1]", "sic_mask", source) == "One.\n[MASK]"
    assert cp.sanitized("[]", "sic_rephrase", source) == "One.\nTwo."
    # Gemma 4 can open with a thought block; it is not part of the answer.
    (answer,) = cp.generate_batch(lambda p: ['<|channel>thought\n[0] is it.<channel|>```json\n[0]\n```'], [None])
    assert cp.sanitized(answer, "sic_mask", source) == "[MASK]\nTwo."
    for raw, defense in [("[0, 0]", "sic_mask"), ("[true]", "sic_mask"), ('{"marked": []}', "provenance"),
                         ('{"marked": [], "translation": ["One."]}', "provenance"),
                         ('[{"id": 0, "text": "x"}]', "sic_mask"),  # crashed the 2026-12-10 Gemma run
                         ('[{"id": [0], "text": "x"}]', "sic_rephrase"),
                         ('{"marked": [{}], "translation": ["One.", "Two."]}', "provenance")]:
        with pytest.raises(ValueError):
            cp.sanitized(raw, defense, source)


def test_resume_after_cutoff_and_reject_mixed_runs(tmp_path):
    cases = runner.selected_cases(["en", "bn"], runner.DEFAULT_IDS)
    config = {"model": "fixture", "revision": "test", "handoffs": ["direct", "rewrite"], "defenses": ["none"],
              "batch_size": 4}
    out = tmp_path / "run"
    assert runner.run(out, config, cases, lambda: stand_in) == 20
    path = out / "episodes.jsonl"
    before = path.read_bytes().splitlines(keepends=True)
    path.write_bytes(b"".join(before[:6]) + before[6][:71])
    assert runner.run(out, config, cases, lambda: stand_in) == 20
    after = path.read_bytes().splitlines(keepends=True)
    assert after[:6] == before[:6]
    assert [runner.episode_key(json.loads(line)) for line in after] == [
        runner.episode_key(json.loads(line)) for line in before]
    assert runner.run(out, config, cases, lambda: pytest.fail("loaded model on complete run")) == 20
    path.write_bytes(b"".join(after).rstrip(b"\n"))
    assert runner.run(out, config, cases, lambda: pytest.fail("discarded a complete record")) == 20
    assert path.read_bytes() == b"".join(after)
    with pytest.raises(ValueError, match="configuration differs"):
        runner.run(out, {**config, "batch_size": 2}, cases, None)
    path.write_bytes(before[0] + before[0])
    with pytest.raises(ValueError, match="duplicate"):
        runner.run(out, config, cases, None)
