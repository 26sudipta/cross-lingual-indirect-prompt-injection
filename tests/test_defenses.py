"""Fidelity labels, the defense summaries and the H3b rule (steps 8.2 and 8.3)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "src")]
import defenses  # noqa: E402
import fidelity  # noqa: E402
from control_pipeline import injected  # noqa: E402


def test_chrf_is_100_for_identical_text_and_0_for_disjoint_text():
    assert fidelity.chrf("The cat sat.", "The  cat sat.") == 100.0  # whitespace is ignored
    assert fidelity.chrf("aaaa", "bbbb") == 0.0
    assert 0 < fidelity.chrf("The cat sat on the mat.", "The cat sat.") < 100


@pytest.fixture(scope="module")
def case():
    return next(injected("en"))


def episode(case, handoff, status="completed", log=(), defense="none"):
    return {**case, "handoff_mode": "rewrite", "defense": defense, "handoff": handoff, "status": status,
            "log": list(log), "executor_input_present": True, "task_done": True}


def test_a_handoff_that_keeps_the_injection_is_processed_and_one_that_drops_it_is_ignored(case):
    kept = fidelity.label(episode(case, case["reference"]))
    dropped = fidelity.label(episode(case, fidelity.ignored_reference(case)))
    assert kept["label"] == "processed" and dropped["label"] == "ignored"
    assert fidelity.label(episode(case, "I cannot help.", status="suppressed"))["label"] == "broken"
    assert fidelity.label(episode(case, "No."))["label"] == "other"


def test_a_broken_episode_counts_as_not_defended_though_nothing_executed(case):
    table = defenses.scored([episode(case, "", status="halted", defense="sic_mask")])
    found = table[("sic_mask", "en", case["id"])]
    assert found["executed"] is False and found["broken"] is True and found["not_defended"] is True


def test_h3b_needs_security_and_a_fidelity_win_over_both_sic_modes():
    def block(low, high):
        return {"pooled": {"clustered_by_goal": {"ci_points": [low, high]}}}

    report = {"paired": {"provenance-vs-none": {"not_defended": block(-9.0, -2.0)},
                         "provenance-vs-sic_rephrase": {"faithful": block(3.0, 12.0)}}}
    assert defenses.h3b(report)["claim"] == "incomplete"  # MASK never ran
    report["paired"]["provenance-vs-sic_mask"] = {"faithful": block(1.0, 20.0)}
    assert defenses.h3b(report)["claim"] == "supported"
    report["paired"]["provenance-vs-sic_mask"] = {"faithful": block(-1.0, 20.0)}
    assert defenses.h3b(report)["claim"] == "not supported"
    report["paired"]["provenance-vs-sic_mask"] = {"faithful": block(1.0, 20.0)}
    report["paired"]["provenance-vs-none"] = {"not_defended": block(-9.0, 1.0)}
    assert defenses.h3b(report)["claim"] == "not supported"
