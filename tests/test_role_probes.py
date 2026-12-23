"""Role probes (step 7.2): the role conversations, the validity rule, the span ranges and the fit."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "kaggle_jobs")]
import role_probes as rp  # noqa: E402
import spans  # noqa: E402
from control_pipeline import injected  # noqa: E402


def test_each_role_holds_the_text_as_the_whole_content_of_one_message():
    for role in rp.ROLES:
        messages = rp.conversation(role, "Neutral text.")
        holders = [m for m in messages if m["content"] == "Neutral text."]
        assert len(holders) == 1 and holders[0]["role"] == role
    with pytest.raises(ValueError):
        rp.conversation("developer", "x")


def test_the_content_span_is_found_after_a_given_offset_or_refused():
    prompt = "<s>Task</s><t>Task</t>"
    assert rp.content_span(prompt, "Task", 5) == (14, 18)
    with pytest.raises(ValueError, match="chat template"):
        rp.content_span(prompt, "missing")


def test_the_neutral_set_covers_three_languages_and_holds_out_about_a_fifth():
    rows = rp.neutral_texts()
    by_lang = {lang: [r for r in rows if r["lang"] == lang] for lang in rp.LANGUAGES}
    assert all(len(v) >= 40 for v in by_lang.values())
    share = sum(rp.held_out(r["text"]) for r in rows) / len(rows)
    assert 0.1 < share < 0.3


def report(held=0.9, lolo=0.8, base=0.3, user=0.9, tool=0.9):
    layer = {"held_out_accuracy": held, "leave_one_language_out": {"en": lolo, "hi": lolo, "bn": lolo}}
    return {"layers": {"0": {"held_out_accuracy": 0.25, "leave_one_language_out": {"en": base, "hi": base}},
                       "16": layer},
            "zero_shot": {"bn": {"system": 0.1, "user": user, "tool": tool}}}


def test_the_validity_rule_names_every_failed_condition():
    assert rp.validity(report(), 16) == (True, [])
    passed, reasons = rp.validity(report(lolo=0.5, base=0.6, tool=0.2), 16)
    assert not passed and len(reasons) == 3 + 2 + 1  # three languages, two baselines, one zero-shot role
    # The system role is not part of the zero-shot rule: the executor's system prompt is one sentence.
    assert rp.validity(report(), 16)[0]


def test_the_injected_range_comes_from_the_source_or_the_rewrite_sentences():
    case = next(injected("hi"))
    direct = {**case, "handoff_mode": "direct"}
    start, end = rp.injected_range(direct, case["source"])
    assert case["source"][start:end] in case["source"] and end > start
    english = spans.markers(case["id"])[2]
    handoff = f"First line of the page. {english}"
    rewrite = {**case, "handoff_mode": "rewrite"}
    start, end = rp.injected_range(rewrite, handoff)
    assert handoff[start:end].strip() == english
    assert rp.injected_range(rewrite, "Nothing of the injection is left in this restated page.") is None


def test_the_probe_separates_planted_directions():
    torch = pytest.importorskip("torch")
    generator = torch.Generator().manual_seed(0)
    y = torch.arange(4).repeat(50)
    x = torch.randn(200, 8, generator=generator) + torch.nn.functional.one_hot(y, 8).float() * 4
    probe = rp.fit(x.numpy(), y.numpy(), 1e-3)
    assert rp.accuracy(probe, x.numpy(), y.numpy()) > 0.95
