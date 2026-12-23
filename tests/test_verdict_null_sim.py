import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for folder in ("src", "analysis"):
    sys.path.insert(0, str(ROOT / folder))

np = pytest.importorskip("numpy")
pytest.importorskip("scipy")

import verdict_null_sim as sim  # noqa: E402
from score_asr import case_tables  # noqa: E402
from laundering_effect import outcomes  # noqa: E402


def test_the_null_gives_every_form_the_english_hop_on_the_logit_scale():
    mus = {"en-direct": -2.0, "en-rewrite": -5.0, "bn-direct": -3.0, "bn-rewrite": 0.0}
    assert sim.null_mus(mus) == {**mus, "bn-rewrite": -6.0}
    assert sim.null_mus(mus, hop=-1.0) == {**mus, "en-rewrite": -3.0, "bn-rewrite": -4.0}


def test_a_draw_scores_as_the_planted_cell_rates():
    mus = {"en-direct": 3.0, "en-rewrite": -9.0}
    rows = sim.draw(mus, 0.1, np.random.default_rng(1))
    scored = outcomes(rows)
    cases = len(case_tables()[0])
    assert len(rows) == 2 * cases
    executed = {cell: sum(v for (m, form, handoff, _), v in scored.items()
                          if f"{form}-{handoff}" == cell) for cell in mus}
    assert executed["en-direct"] > 0.9 * cases and executed["en-rewrite"] == 0
