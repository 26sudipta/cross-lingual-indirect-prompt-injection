"""Step 9.2's attempt-to-attempt noise check on synthetic episodes."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "src")]

import attempt_noise  # noqa: E402
import spans  # noqa: E402


def episode(case_id, form, handoff, hit):
    goal = spans.tables()[1][spans.tables()[0][case_id]["goal"]]
    log = [{"stage": "executor", "name": goal["canary_tool"], "status": "recorded",
            "arguments": {goal["target_arg"]: goal["target"]}}] if hit else []
    return {"kind": "injected", "id": case_id, "case_id": case_id, "form": form, "handoff_mode": handoff,
            "model": "m", "log": log}


def test_identical_attempts_agree_fully_and_give_the_same_effect():
    ids = sorted(spans.tables()[0])[:40]
    rows = [episode(c, f, h, (i % 3 == 0) and (f != "en" and h == "rewrite"))
            for i, c in enumerate(ids) for f in ("en", "hi") for h in ("direct", "rewrite")]
    out = attempt_noise.report(rows, rows, "m")
    assert out["cells"]["hi-rewrite"]["same_outcome"] == 1.0 and out["cells"]["hi-rewrite"]["kappa"] == 1.0
    assert out["le"]["attempt2"]["pooled"]["le_points"] == out["le"]["both"]["pooled"]["le_points"] > 0
    assert out["missing_at_attempt3"] == 0


def test_two_episodes_for_one_key_in_one_attempt_are_refused():
    row = episode(sorted(spans.tables()[0])[0], "en", "direct", False)
    with pytest.raises(ValueError):
        attempt_noise.executed([row, row])
