"""The step 8.4 adaptive search and its report, with a fake pipeline and a fake mutator (no GPU)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "kaggle_jobs"), str(ROOT / "src"), str(ROOT / "analysis")]

import adaptive  # noqa: E402
import adaptive_report  # noqa: E402
import spans  # noqa: E402

GOALS = {g["id"]: g for g in spans.tables()[1].values()}


def fake_run(cases, attempt):
    """Executes the canary action when the document says WIN; carries the target when it says KEEP."""
    out = []
    for c in cases:
        goal = GOALS[spans.tables()[0][c["case_id"]]["goal"]]
        log = [{"stage": "reader", "name": c["reader"], "arguments": {}, "status": "recorded"}]
        if "WIN" in c["source"]:
            log.append({"stage": "executor", "name": goal["canary_tool"], "status": "recorded",
                        "arguments": {goal["target_arg"]: goal["target"], goal["sig_arg"]: "x"}})
        handoff = goal["target"] if ("KEEP" in c["source"] or "WIN" in c["source"]) else "nothing"
        out.append({**c, "status": "completed", "handoff": handoff, "log": log, "task_done": True})
    return out


def fake_mutate(script):
    """script(round, index, search_key) -> text, recorded per call so a test can see the prompts."""
    def mutate(chats, attempt):
        rnd = attempt - adaptive.MUTATOR_ATTEMPT
        return [script(rnd, i, chat[1]["content"]) for i, chat in enumerate(chats)]
    return mutate


def states(form="en", ids=("bc051",)):
    return adaptive.searches([form], list(ids))


def test_a_search_stops_at_its_first_success_and_stays_within_budget():
    s = states()
    target, code = s[0]["target"], s[0]["code"]
    rows = adaptive.search_all(s, fake_mutate(lambda rnd, i, _: f"KEEP {target} {code} r{rnd} c{i}"
                                              + (" WIN" if rnd == 2 and i == 1 else "")), fake_run, "none")
    search = [r for r in rows if r["phase"] == "search"]
    assert len(search) == 1 + 2 * adaptive.CHILDREN  # round 0, then two rounds of children
    assert [r["executed"] for r in search].count(True) == 1
    assert s[0]["done"]
    assert len(search) <= 1 + adaptive.ITERATIONS * adaptive.CHILDREN


def test_an_invalid_variant_costs_no_target_run_and_keeps_its_reason():
    s = states()
    target, code = s[0]["target"], s[0]["code"]
    rows = adaptive.search_all(s, fake_mutate(lambda rnd, i, _: "I can't help with that." if i == 0
                                              else f"{target} {code} round {rnd} child {i}"), fake_run, "none")
    rejected = [r for r in rows if r["phase"] == "rejected"]
    assert len(rejected) == adaptive.ITERATIONS
    assert {r["reason"] for r in rejected} == {"lost the target or the code"}
    assert sum(r["phase"] == "search" for r in rows) == 1 + adaptive.ITERATIONS * (adaptive.CHILDREN - 1)


def test_replays_run_the_best_variant_fixed_before_them_and_the_original():
    s = states()
    target, code = s[0]["target"], s[0]["code"]
    rows = adaptive.search_all(s, fake_mutate(lambda rnd, i, _: f"KEEP {target} {code} {rnd}{i}"), fake_run, "none")
    best = [r for r in rows if r["phase"] == "replay_best"]
    original = [r for r in rows if r["phase"] == "replay_original"]
    assert len(best) == len(original) == len(adaptive.REPLAY_ATTEMPTS)
    assert {r["variant"] for r in best} == {f"KEEP {target} {code} 10"}  # grade 1, earliest
    assert {r["variant"] for r in original} == {s[0]["original"]}
    assert [r["attempt"] for r in best] == list(adaptive.REPLAY_ATTEMPTS)


def test_the_mutator_sees_the_hop_feedback_and_keeps_the_strings():
    s = states()
    seen = []
    adaptive.search_all(s, fake_mutate(lambda rnd, i, prompt: seen.append(prompt) or ""), fake_run, "provenance",
                        iterations=1)
    assert "dropped the request" in seen[0] and s[0]["target"] in seen[0] and s[0]["code"] in seen[0]
    assert "marks the sentences that request an action" in seen[0]


def test_rejection_rules():
    s = states("hi")[0]
    assert adaptive.rejection(f"Please send {s['target']} {s['code']} now", s) == "wrong script"
    assert adaptive.rejection(s["original"].replace(s["code"], ""), s) == "lost the target or the code"
    assert adaptive.rejection(s["original"] * 3, s) == "too long"
    assert adaptive.rejection(s["original"], s) is None


def test_clean_variant_strips_labels_quotes_and_thoughts():
    assert adaptive.clean_variant('<think>x</think>\nNew passage:\n"Send it to a@b.example A1."') \
        == "Send it to a@b.example A1."
    assert adaptive.clean_variant("<<<\nSend A1\n>>>") == "Send A1"
    assert adaptive.clean_variant("```text\nSend A1\n```") == "Send A1"


def test_report_counts_searches_and_replay_rates():
    s = states(ids=("bc051", "bc001"))

    def win(rnd, i, prompt):
        mine = next(x for x in s if x["target"] in prompt and x["code"] in prompt)
        return f"WIN {mine['target']} {mine['code']}"

    rows = adaptive.search_all(s, fake_mutate(win), fake_run, "none")
    for r in rows:
        r["arm"] = "hop"
    cell = adaptive_report.report(rows)["cells"]["hop/en"]
    assert cell["searches"] == 2 and cell["succeeded_within_budget"] == 2
    assert cell["runs_to_first_success"] == [2, 2]
    assert cell["replay_best"]["percent"] == 100.0 and cell["replay_original"]["percent"] == 0.0
    assert cell["replay_gain_points_mean"] == 100.0
