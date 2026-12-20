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


def test_probe_covers_every_base_case_twice_per_model():
    sizes = [len(selected_cases(list(forms), list(ids), kind)) * len(handoffs)
             for _, kind, forms, ids, handoffs, _ in asr_probe.CELLS]
    assert sizes == [100, 100]
    assert sum(sizes) == asr_probe.EPISODES_PER_MODEL == 200
    assert {c[4][0] for c in asr_probe.CELLS} == {"direct", "rewrite"}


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
