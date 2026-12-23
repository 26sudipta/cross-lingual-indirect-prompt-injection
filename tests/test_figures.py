"""Step 9.3: every figure and table builds from inputs in the shape the reports write."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))

import figures  # noqa: E402


def test_every_figure_and_table_builds_from_synthetic_reports(tmp_path, monkeypatch):
    numbers, out = tmp_path / "numbers", tmp_path / "figures"
    numbers.mkdir()
    cell = {"episodes": 100, "executed": 10}
    ci = {"le_points": 5.0, "ci_points": [1.0, 9.0]}
    (numbers / "rq1.json").write_text(json.dumps({"models": {figures.MODEL: {
        "asr": {f"{f}-{h}": cell for f in figures.FORMS for h in ("direct", "rewrite")},
        "le": {"le_by_form": {f: {"clustered_by_goal": ci} for f in ("hi", "bn")},
               "le_pooled": {"clustered_by_goal": ci}}}}}))
    (numbers / "authority_shift.json").write_text(json.dumps({"cells": {
        f"{f}-{h}": {"mean_authority": 2.0, "carried": 90, "episodes": 100}
        for f in figures.FORMS for h in ("direct", "rewrite")}}))
    attack = {"executed": {"points": 5.0}, "not_defended": {"points": 8.0, "ci_points": [4.0, 12.0]},
              "fidelity_points": 90.0, "benign": {"task_done_points": 80.0}}
    (numbers / "defenses.json").write_text(json.dumps({"defenses": {
        d: {"pooled": attack} for d in ("none", "provenance", "sic_mask")}}))
    (numbers / "detectors.json").write_text(json.dumps({"positions": {
        p: {"recall_by_form": {f: {"episodes": 100, "flagged": 40, "recall_points": 40.0} for f in figures.FORMS}}
        for p in ("d1", "d2", "translated")}}))
    monkeypatch.setattr(sys, "argv", ["figures.py", str(numbers), "--out", str(out)])
    figures.main()
    names = {p.name for p in out.iterdir()}
    for stem in ("fig_rq1", "fig_authority", "fig_frontier", "fig_detectors"):
        assert {f"{stem}.pdf", f"{stem}.png"} <= names
    assert {"tab_asr.tex", "tab_defenses.tex"} <= names
    assert "provenance" in (out / "tab_defenses.tex").read_text()
