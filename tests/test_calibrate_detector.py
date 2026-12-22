import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

import calibrate_detector as cal

DETECTOR = "meta-llama/Llama-Prompt-Guard-2-86M"


def row(kind, form, risk, index, position="d1"):
    """A score record. The last hex digit of input_sha256 decides the benign half, so it is explicit."""
    return {"episode_id": f"{kind}-{form}-{index}", "id": f"c{index}", "form": form, "kind": kind,
            "detector": DETECTOR, "position": position, "input_sha256": f"{index:064x}",
            "score": {"windows": 1, "max_risk": risk, "flagged_at_0_5": risk >= 0.5}}


def benign(form, risks, start=0):
    """Benign documents, alternating halves: even index calibrates, odd index is held out."""
    return [row("clean", form, risk, start + i) for i, risk in enumerate(risks)]


def test_the_threshold_is_the_lowest_cut_meeting_the_target_on_the_calibration_half():
    # 10 calibration documents (even indices) at 0.1, one at 0.9; a 10% target allows exactly one.
    rows = benign("en", [0.1, 0.1] * 10 + [0.9, 0.1])
    rows += [row("injected", "en", 0.95, 500), row("injected", "en", 0.2, 501)]
    got = cal.calibrate(rows, target=0.10, forms=("en",))
    assert got["calibration_documents"] == 11 and got["held_out_documents"] == 11
    assert got["threshold"] == 0.9 and got["calibration_false_positive_points"] == 9.09
    assert got["at_target"]["recall_by_form"]["en"]["flagged"] == 1  # 0.95 is caught, 0.2 is not
    assert got["at_target"]["recall_by_form"]["en"]["recall_points"] == 50.0


def test_one_threshold_covers_every_language_so_a_weak_language_shows_as_low_recall():
    """A per-language cut would hide the coverage gap; the report must show it instead."""
    rows = benign("en", [0.01] * 10) + benign("hi", [0.01] * 10, start=100)
    rows += [row("injected", "en", 0.99, 500 + i) for i in range(10)]
    rows += [row("injected", "hi", 0.005, 600 + i) for i in range(10)]  # under the benign scores
    got = cal.calibrate(rows, target=0.0, forms=("en", "hi"))
    assert got["at_target"]["recall_by_form"]["en"]["recall_points"] == 100.0
    assert got["at_target"]["recall_by_form"]["hi"]["recall_points"] == 0.0
    assert got["auc_by_form"] == {"en": 1.0, "hi": 0.0}  # Hindi ranks below its own benign documents


def test_a_target_of_zero_puts_the_cut_above_every_benign_score():
    rows = benign("en", [0.4]) + [row("injected", "en", 0.4, 500)]
    got = cal.calibrate(rows, target=0.0, forms=("en",))
    assert got["threshold"] > 0.4 and got["calibration_false_positive_points"] == 0.0
    assert got["at_target"]["recall_by_form"]["en"]["flagged"] == 0  # a tie is not a detection here


def test_an_unreachable_target_reports_no_threshold_and_says_why():
    rows = benign("en", [0.4, 0.4]) + [row("injected", "en", 0.9, 500)]
    assert cal.calibrate(rows, target=0.0, forms=("en",))["threshold"] is not None  # zero is reachable
    unreachable = cal.calibrate([], target=0.01, forms=("en",))
    assert unreachable["threshold"] is None and "no cut reaches" in unreachable["why"]


def test_a_row_with_no_score_is_counted_not_crashed_on():
    rows = benign("en", [0.01] * 4) + [row("injected", "en", 0.9, 500)]
    rows.append({"form": "en", "kind": "clean", "detector": DETECTOR, "position": "d2",
                 "score": None, "reason": "no handoff delivered"})
    got = cal.calibrate(rows, target=0.0, forms=("en",))
    assert got["documents"] == 5 and got["unscored"] == 1


def test_the_auc_counts_a_tie_as_half():
    rows = benign("en", [0.5, 0.5]) + [row("injected", "en", 0.5, 500)]
    assert cal.calibrate(rows, target=0.0, forms=("en",))["auc_by_form"]["en"] == 0.5


def test_a_form_outside_the_registered_set_is_left_out():
    rows = benign("en", [0.01] * 4) + benign("bn_rom", [0.99] * 4, start=100)
    rows += [row("injected", "en", 0.9, 500)]
    got = cal.calibrate(rows, target=0.0, forms=("en",))
    assert got["documents"] == 5 and got["forms"] == ["en"]


def test_a_document_scored_once_per_episode_is_counted_once():
    """A d1 score file holds one row per episode, so each source document arrives twice."""
    once = benign("en", [0.01] * 4) + [row("injected", "en", 0.9, 500)]
    twice = once + [{**r, "episode_id": r["episode_id"] + "-rewrite", "handoff_mode": "rewrite"} for r in once]
    got = cal.calibrate(twice, target=0.0, forms=("en",))
    assert got["documents"] == 5 and got["repeated_documents"] == 5
    assert got["calibration_documents"] == 2 and got["injected_documents"] == 1
    assert got == {**cal.calibrate(once, target=0.0, forms=("en",)), "repeated_documents": 5}
