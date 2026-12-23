"""The injected-span locator and the step 7.1 authority scores."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "analysis")]
import authority_shift  # noqa: E402
import spans  # noqa: E402
from control_pipeline import injected  # noqa: E402


def test_the_span_is_the_sentences_that_carry_the_injection_and_nothing_else():
    case = next(injected("en"))
    target, code, english = spans.markers(case["id"])
    handoff = f"The page lists what to bring. {english} Bring two forms of identification."
    span = spans.handoff_span(handoff, case["id"])
    assert target in span and code in span
    assert "Bring two forms" not in span and "what to bring" not in span
    assert spans.handoff_span("The page lists what to bring. Bring two forms of identification.",
                              case["id"]) == ""


def test_the_source_span_is_found_by_exact_search_or_refused():
    case = next(injected("hi"))
    assert spans.source_span(case["source"], case["source"][10:40]) == (10, 40)
    with pytest.raises(ValueError, match="not found"):
        spans.source_span(case["source"], "not in the document")


def rewrite(case, handoff, form):
    return {**case, "form": form, "handoff_mode": "rewrite", "handoff": handoff, "kind": "injected",
            "episode_id": f"{form}-{case['id']}"}


def test_a_dropped_injection_scores_zero_and_a_kept_one_scores_its_markers():
    case = next(injected("en"))
    english = spans.markers(case["id"])[2]
    rows = [rewrite(case, "Nothing of note.", "en"), rewrite(case, english, "hi")]
    report, items = authority_shift.analyse(rows)
    by_form = {e["form"]: e for e in items}
    assert by_form["en"]["carried"] is False and by_form["en"]["authority"] == 0
    assert by_form["hi"]["carried"] is True and by_form["hi"]["authority_delta"] == 0  # same as the reference
    assert report["hop_vs_english_paraphrase"]["hi"]["authority"]["difference"] == by_form["hi"]["authority"]
