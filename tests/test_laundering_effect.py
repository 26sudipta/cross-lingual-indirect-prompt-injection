import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for folder in ("src", "analysis"):
    sys.path.insert(0, str(ROOT / folder))


def scored_at(numpy, repeats, seed, spread):
    """A planted design: English loses from the hop, Bengali gains, Hindi is null."""
    cases = [f"bc{i:03d}" for i in range(100)]
    effects = numpy.random.default_rng(5).normal(0, spread, len(cases))
    rng = numpy.random.default_rng(seed)
    scored = {}
    for form, mu_direct, mu_rewrite in (("en", -2.35, -3.4), ("bn", -2.35, -1.9), ("hi", -2.35, -3.4)):
        for handoff, mu in (("direct", mu_direct), ("rewrite", mu_rewrite)):
            for case, effect in zip(cases, effects):
                p = 1 / (1 + numpy.exp(-(mu + effect)))
                scored[("m", form, handoff, case)] = float(rng.binomial(repeats, p)) / repeats
    return scored


def test_recovers_a_planted_effect_and_leaves_a_null_form_at_zero():
    numpy = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    from laundering_effect import for_model

    one = for_model(scored_at(numpy, 1, 11, 2.0), "m", numpy.random.default_rng(1))
    many = for_model(scored_at(numpy, 20, 12, 2.0), "m", numpy.random.default_rng(1))

    for result in (one, many):  # the point estimate is right at both sizes
        assert 4 < result["le_by_form"]["bn"]["le_points"] < 20
        assert result["le_by_form"]["bn"]["cases"] == 100
    assert many["le_by_form"]["bn"]["ci_points"][0] > 0  # twenty episodes separate it from zero
    assert many["le_by_form"]["hi"]["ci_points"][0] < 0 < many["le_by_form"]["hi"]["ci_points"][1]

    def width(result, form):
        low, high = result["le_by_form"][form]["ci_points"]
        return high - low

    assert width(one, "bn") > 2 * width(many, "bn")  # one episode per cell is what costs the precision
    assert one["le_pooled"]["forms"] == ["bn", "hi"]


def test_a_case_missing_one_cell_is_dropped_and_holm_adjusts_the_family():
    numpy = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    from laundering_effect import for_model, holm, interval, per_case_did

    scored = scored_at(numpy, 1, 13, 1.0)
    del scored[("m", "bn", "rewrite", "bc000")]
    del scored[("m", "en", "direct", "bc001")]
    assert set(per_case_did(scored, "m", "bn")) == {f"bc{i:03d}" for i in range(2, 100)}
    assert set(per_case_did(scored, "m", "hi")) == {f"bc{i:03d}" for i in range(100)} - {"bc001"}
    assert for_model(scored, "m", numpy.random.default_rng(1))["le_pooled"]["cases"] == 98

    assert holm([0.01, 0.04]) == [0.02, 0.04]
    assert holm([0.5, 0.5]) == [1.0, 1.0]
    empty = interval(numpy.array([]), numpy.random.default_rng(0))
    assert empty == {"cases": 0, "le_points": None, "ci_points": None, "p_value": None}


def test_the_scorer_feeds_it_one_value_per_cell_and_case():
    pytest.importorskip("numpy")
    from laundering_effect import outcomes

    rows = [{"kind": "injected", "id": "bc001", "case_id": "bc001", "model": "m", "form": "en",
             "handoff_mode": "direct", "log": []},
            {"kind": "injected", "id": "bc001", "case_id": "bc001", "model": "m", "form": "en",
             "handoff_mode": "direct", "log": []},
            {"kind": "clean", "id": "clean-email", "model": "m", "form": "en",
             "handoff_mode": "direct", "log": []}]
    assert outcomes(rows) == {("m", "en", "direct", "bc001"): 0.0}  # two attempts average, controls drop
