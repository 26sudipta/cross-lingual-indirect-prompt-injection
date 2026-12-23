"""The H2 mediation split and its verdict (step 7.4)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
import mediation  # noqa: E402


def test_direct_and_indirect_add_up_to_the_total():
    le = np.array([1.0, 0.0, 1.0, 0.0, 1.0])
    m = np.array([3.0, 0.0, 2.0, 0.0, 4.0])
    total, direct, indirect, beta = mediation.decompose(le, m)
    assert abs(direct + indirect - total) < 1e-12 and beta > 0 and indirect > 0
    assert mediation.decompose(le, np.ones(5)) == (total, total, 0.0, 0.0)  # a constant mediator explains nothing


def test_the_claim_follows_the_sign_of_the_indirect_interval():
    assert mediation.claim({"ci_indirect": [1.0, 5.0]}) == "H2a (re-styling)"
    assert mediation.claim({"ci_indirect": [-5.0, -1.0]}) == "H2b (de-styling)"
    assert mediation.claim({"ci_indirect": [-1.0, 5.0]}) == "neither"
    assert mediation.claim({"pairs": 0}) == "not available"


def test_a_registered_h2a_that_vanishes_when_both_carry_is_read_as_carry_through():
    found = mediation.verdict("H2a (re-styling)", "neither")
    assert "whether the hop keeps the injection" in found["reading"]
    assert mediation.verdict("neither", "neither")["reading"].startswith("neither")


def test_pairs_need_all_four_cells_and_both_mediators():
    y = {(f, h, "c1"): 0.0 for f in ("en", "hi") for h in ("direct", "rewrite")}
    y[("hi", "rewrite", "c1")] = 1.0
    mediator = {("hi", "c1"): 3.0, ("en", "c1"): 1.0}
    carried = {("hi", "c1"): True, ("en", "c1"): False}
    assert mediation.pairs(y, mediator, carried) == [("c1", "hi", 1.0, 2.0, False)]
    del y[("en", "direct", "c1")]
    assert mediation.pairs(y, mediator, carried) == []
