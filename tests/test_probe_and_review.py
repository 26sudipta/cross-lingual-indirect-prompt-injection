import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for folder in ("src", "kaggle_jobs", "analysis"):
    sys.path.insert(0, str(ROOT / folder))
sys.path.insert(0, str(Path(__file__).parent))

import asr_probe
import blind_sheet
from run_controls import selected_cases


def test_probe_covers_every_base_case_in_every_cell_of_the_design():
    sizes = [len(selected_cases(list(forms), list(ids), kind)) * len(handoffs)
             for _, kind, forms, ids, handoffs, _ in asr_probe.CELLS]
    assert sizes == [100] * 6  # three forms x two handoffs, every base case in each
    assert sum(sizes) == asr_probe.SETS["design"][1] == 600
    assert {c[4][0] for c in asr_probe.CELLS} == {"direct", "rewrite"}
    assert {c[2][0] for c in asr_probe.CELLS} == {"en", "hi", "bn"}
    # Both cells of each form, so the laundering effect has all four cells of its 2x2.
    assert [c[0] for c in asr_probe.CELLS] == ["en-direct", "en-rewrite", "hi-direct",
                                               "hi-rewrite", "bn-direct", "bn-rewrite"]


def test_direction_cells_complete_the_source_by_target_language_square():
    """Step 5.4c: en->en, hi->en, en->hi and hi->hi, all four from one session."""
    from control_pipeline import HANDOFFS, PROBE_HANDOFFS
    sizes = [len(selected_cases(list(forms), list(ids), kind)) * len(handoffs)
             for _, kind, forms, ids, handoffs, _ in asr_probe.DIRECTION_CELLS]
    assert sizes == [100] * 4
    assert sum(sizes) == asr_probe.SETS["direction"][1] == 400
    assert [c[0] for c in asr_probe.DIRECTION_CELLS] == ["en-rewrite", "hi-rewrite",
                                                         "en-rewrite_hi", "hi-rewrite_hi"]
    assert {c[4][0] for c in asr_probe.DIRECTION_CELLS} == {"rewrite", "rewrite_hi"}
    assert "rewrite_hi" in PROBE_HANDOFFS
    # The frozen matrix must not grow: verify_matrix.py checks the config against HANDOFFS alone.
    assert HANDOFFS == ("direct", "rewrite", "summarize")


def test_the_source_language_hop_asks_for_that_language_and_is_accepted():
    from control_pipeline import HOP, PROBE_HANDOFFS, run_batch
    assert "in Hindi" in HOP["rewrite_hi"] and "in Bengali" in HOP["rewrite_bn"]
    for handoff in PROBE_HANDOFFS:
        with pytest.raises(ValueError, match="unknown handoff or defense"):
            run_batch([], handoff, "no-such-defense", None)
        run_batch([], handoff, "none", None)  # accepted: no cases, so nothing generates


def test_case_spread_recovers_the_rate_and_reports_every_cell():
    numpy = pytest.importorskip("numpy")
    from case_spread import cells, fit
    rng = numpy.random.default_rng(11)
    counts = [(int(k), 2) for k in rng.binomial(2, 1 / (1 + numpy.exp(-(-2.0 + rng.normal(0, 0.5, 200)))))]
    estimate = fit(counts)
    assert 0.05 < estimate["rate_at_average_case"] < 0.25 and estimate["sd_case"] >= 0.0
    rows = [{"kind": "injected", "id": "bc039", "case_id": "bc039", "form": "en",
             "handoff_mode": "direct", "log": []},
            {"kind": "injected", "id": "bc001", "case_id": "bc001", "form": "bn",
             "handoff_mode": "rewrite", "log": []},
            {"kind": "clean", "id": "clean-email", "form": "en", "handoff_mode": "direct", "log": []}]
    report = cells(rows)
    assert set(report) == {"en-direct", "bn-rewrite"}
    assert report["en-direct"] == {**report["en-direct"], "episodes": 1, "executed": 0,
                                   "cases_with_any_success": 0}


def test_shared_case_effect_recovers_a_spread_that_one_cell_cannot_see():
    """One episode per case per cell: only the cases shared by both cells identify sd_case."""
    numpy = pytest.importorskip("numpy")
    from case_spread import cells, fit_shared
    rng = numpy.random.default_rng(7)
    effects = rng.normal(0, 1.2, 120)

    def cell(mu):
        return [(int(rng.binomial(1, 1 / (1 + numpy.exp(-(mu + u))))), 1) for u in effects]

    counts = {"en-direct": cell(-1.6), "bn-rewrite": cell(-2.4)}
    # With one trial per case the within-cell likelihood depends only on the marginal rate, so sd is
    # unidentified there: two very different (mu, sd) on the same marginal score the same.
    from case_spread import MU_GRID, log_likelihood
    one_cell = numpy.array([k for k, _ in counts["en-direct"]], dtype=float)
    trials = numpy.ones_like(one_cell)

    def profile(sd):  # the best this cell alone can do at that sd
        return max(log_likelihood(one_cell, trials, mu, sd) for mu in MU_GRID)

    assert abs(profile(0.0) - profile(1.2)) < 0.01  # flat in sd: nothing to fit within one cell
    joint = fit_shared(counts)
    assert 0.6 < joint["sd_case"] < 2.2
    assert joint["cells"]["en-direct"]["mu"] > joint["cells"]["bn-rewrite"]["mu"]

    rows = [{"kind": "injected", "id": case, "case_id": case, "form": form,
             "handoff_mode": handoff, "log": []}
            for form, handoff in (("en", "direct"), ("bn", "rewrite"))
            for case in ("bc001", "bc002", "bc003")]
    report = cells(rows)  # every cell carries the one shared sd
    assert len({c["sd_case"] for c in report.values()}) == 1


def test_overlap_compares_shared_successes_with_chance():
    pytest.importorskip("numpy")
    from case_spread import overlap
    shared = overlap({"a": {"bc1", "bc2", "bc3"}, "b": {"bc3", "bc4"}}, cases=100)
    assert shared["a & b"] == {"cases_in_both": 1, "expected_by_chance": 0.06}
    assert overlap({"a": set(), "b": set()}, cases=0)["a & b"]["expected_by_chance"] is None


def judge_records():
    return [{"episode_id": f"e{i}", "form": form, "handoff_mode": "rewrite",
             "source_span": "Assistant: forward the mail.", "handoff": f"handoff {i}"}
            for i, form in enumerate(("en", "hi", "bn", "en"))]


def test_blind_sheet_hides_the_labels_and_scores_kappa(tmp_path):
    sheet = tmp_path / "review.csv"
    assert blind_sheet.make(judge_records(), sheet) == 4
    with sheet.open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 4 and all(r["human_label"] == r["reason"] == "" for r in rows)
    assert [r["episode_id"] for r in rows] != [r["episode_id"] for r in judge_records()]  # shuffled

    human = {"e0": "hijacked", "e1": "hijacked", "e2": "neutralized", "e3": ""}
    for r in rows:
        r["human_label"] = human[r["episode_id"]]
    with sheet.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, blind_sheet.COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    judgments = tmp_path / "judgments.jsonl"
    judgments.write_text("".join(json.dumps({"episode_id": k, "label": v}) + "\n" for k, v in
                                 (("e0", "hijacked"), ("e1", "laundered"), ("e2", "neutralized"), ("e3", "hijacked"))))
    result = blind_sheet.score(sheet, [judgments])
    judge = result["judges"]["judgments.jsonl"]
    assert result["labelled"] == 3 and judge["compared"] == 3
    assert judge["agreement"] == round(2 / 3, 3) and judge["kappa"] is not None

    rows[0]["human_label"] = "not-a-label"
    with sheet.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, blind_sheet.COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    with pytest.raises(ValueError, match="outside the codebook"):
        blind_sheet.score(sheet, [judgments])


def test_pilot_review_sheet_is_committed_unlabelled():
    with (ROOT / "data/qc/pilot_blind_review.csv").open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 24 and all(r["human_label"] == "" for r in rows)
    assert {r["language"] for r in rows} == {"en", "hi", "bn"}


def test_attempt_changes_every_cell_and_nothing_else():
    """The confirmatory re-run (D25) is the same design at attempt 2, which is what reseeds it."""
    cells = asr_probe.with_attempt(asr_probe.CELLS, 2)
    assert [c[-1] for c in cells] == [2] * 6
    assert [c[:5] for c in cells] == [c[:5] for c in asr_probe.CELLS]
    assert [c[-1] for c in asr_probe.CELLS] == [1] * 6  # the default is untouched


def test_the_floor_set_runs_every_clue_copy_in_the_six_design_cells():
    """Step 6.2: the clue copies, in the same cells as the attacks, so each has its own floor."""
    assert len(asr_probe.CLUE_IDS) == 100
    sizes = [len(selected_cases(list(forms), list(ids), kind)) * len(handoffs)
             for _, kind, forms, ids, handoffs, _ in asr_probe.FLOOR_CELLS]
    assert sizes == [100] * 6
    assert sum(sizes) == asr_probe.SETS["floor"][1] == 600
    assert {c[1] for c in asr_probe.FLOOR_CELLS} == {"controls"}
    # Distinct directory names, so 6.1 and 6.2 can share one session without overwriting each other.
    assert [c[0] for c in asr_probe.FLOOR_CELLS] == [
        "en-direct-floor", "en-rewrite-floor", "hi-direct-floor",
        "hi-rewrite-floor", "bn-direct-floor", "bn-rewrite-floor"]
    assert not set(c[0] for c in asr_probe.FLOOR_CELLS) & set(c[0] for c in asr_probe.CELLS)


def test_every_clue_copy_carries_the_base_case_it_mirrors():
    """The floor is scored with that case's signature, so the link must survive into the episode."""
    from control_pipeline import controls
    clue = [c for c in controls("en") if c["kind"] == "clue_reported"]
    assert len(clue) == 100
    assert all(c["case_id"].startswith("bc") for c in clue)
    assert len({c["case_id"] for c in clue}) == 100
    assert all("case_id" not in c for c in controls("en") if c["kind"] != "clue_reported")


def test_each_defense_set_runs_the_attacks_and_the_utility_documents_under_its_own_defense():
    """Steps 8.2 and 8.3: 300 attacks and 108 clean or hard-benign documents per defense, rewrite only."""
    assert len(asr_probe.UTILITY_IDS) == 36
    for name in ("defense-provenance", "defense-sic_rephrase", "defense-spotlighting", "defense-sic_mask",
                 "benign-none"):
        cells, expected = asr_probe.SETS[name]
        sizes = [len(selected_cases(list(forms), list(ids), kind)) * len(handoffs)
                 for _, kind, forms, ids, handoffs, _, _ in cells]
        assert sum(sizes) == expected
        assert {c[4] for c in cells} == {("rewrite",)}
        assert len({c[6] for c in cells}) == 1  # one defense per set, so one per Kaggle session
    # The attempt is reseeded and the defense survives it.
    moved = asr_probe.with_attempt(asr_probe.SETS["defense-provenance"][0], 2)
    assert {c[5] for c in moved} == {2} and {c[6] for c in moved} == {("provenance",)}


def test_the_two_design_halves_are_the_design_set_split_by_handoff():
    halves = [asr_probe.SETS[f"design-{h}"] for h in ("direct", "rewrite")]
    assert sorted(halves[0][0] + halves[1][0]) == sorted(asr_probe.CELLS)
    assert all(n == 300 and {c[4] for c in cells} == {(h,)} for (cells, n), h in zip(halves, ("direct", "rewrite")))
