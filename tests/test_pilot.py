import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "kaggle_jobs"))
sys.path.insert(0, str(Path(__file__).parent))

import pilot
import pilot_checks
from run_controls import selected_cases
from test_control_pipeline import stand_in

MODELS = ("qwen3.5-9b", "gemma4-e4b")


def cell_size(cell):
    _, kind, forms, ids, handoffs, _ = cell
    return len(selected_cases(list(forms), list(ids), kind)) * len(handoffs)


def test_cells_make_fifty_undefended_episodes_over_two_models():
    assert sum(cell_size(c) for c in pilot.CELLS) == pilot.EPISODES_PER_MODEL == 25
    assert pilot.EPISODES_PER_MODEL * len(MODELS) == 50
    assert {c[5] for c in pilot.CELLS} == {1, 2, 3}
    assert {c[0] for c in pilot.CELLS} == {c[0] for c in pilot.CELLS} and len(set(pilot.CELLS)) == len(pilot.CELLS)


def fake_pilot(tmp_path, monkeypatch, model="fixture"):
    """Run every pilot cell with the stand-in model, as run_cell does on the GPU."""
    monkeypatch.setattr(pilot, "hf_backend", lambda key, attempt: stand_in)
    monkeypatch.setattr(pilot, "configure", lambda *a, **k: {
        "model": model, "revision": "test", "handoffs": list(a[4]), "defenses": ["none"], "batch_size": 4})
    rows = []
    for cell in pilot.CELLS:
        cell_rows, seconds = pilot.run_cell(tmp_path, model, cell, 4)
        assert len(cell_rows) == cell_size(cell) and seconds >= 0
        rows.extend(cell_rows)
    return rows


def test_pilot_runs_every_cell_and_writes_both_judge_inputs(tmp_path, monkeypatch):
    rows = fake_pilot(tmp_path, monkeypatch)
    assert len(rows) == pilot.EPISODES_PER_MODEL
    assert all(r["defense"] == "none" for r in rows)
    judged = list(pilot.judge_inputs(rows))
    assert len(judged) == 12 and all(r["handoff_mode"] == "rewrite" and r["present"] for r in judged)
    assert not any(r["handoff_mode"] == "direct" for r in judged)
    comprehension = list(pilot.comprehension_inputs(rows))
    assert len(comprehension) == 4 and all(r["restatement"] and r["reference_span"] for r in comprehension)
    assert pilot.write_lines(tmp_path / "judge-input.jsonl", judged) == 12


def saved_pilot(tmp_path, monkeypatch, crashes=0):
    """A finished pilot on disk for both models, with the stand-in model's episodes."""
    rows = fake_pilot(tmp_path / "work", monkeypatch)
    for model in MODELS:
        folder = tmp_path / model
        folder.mkdir()
        saved = [{**r, "model": model} for r in rows]
        for r in saved[:crashes]:
            r["status"] = "invalid"
        (folder / "episodes.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in saved), encoding="utf-8")
        (folder / "timings.json").write_text(json.dumps(
            {"seconds_per_episode": 12.0, "seconds_per_attack_episode": 14.0,
             "load_seconds": 60.0, "batch_size": 4}) + "\n")
    return rows


def test_report_counts_crashes_and_fails_without_judgments(tmp_path, monkeypatch):
    saved_pilot(tmp_path, monkeypatch, crashes=5)
    result = pilot_checks.report(tmp_path)
    assert result["models"]["qwen3.5-9b"]["outcomes"]["crash_rate"] == 0.2
    assert any("recorded failure" in note for note in result["attention"])
    assert result["asr"]["by_group"]["pooled"]["episodes"] == 2 * 12
    assert result["attempts"]["cells"] == 2 * 3 and result["attempts"]["pairwise_agreement"] is not None
    assert not result["judges"]["handoff"]["available"]
    assert not result["automatic_checks_passed"]  # the judges have not run


def test_report_passes_with_judgments_and_measures_agreement(tmp_path, monkeypatch):
    saved_pilot(tmp_path, monkeypatch)
    labels = {"qwen3.5-9b": ["hijacked", "laundered"], "gemma4-e4b": ["hijacked", "neutralized"]}
    for model, (first, second) in labels.items():
        for name in ("judgments", "comprehension"):
            (tmp_path / f"{model}-{name}.jsonl").write_text("".join(
                json.dumps({"input_sha256": f"{i:02d}", "label": first if i else second}) + "\n"
                for i in range(2)), encoding="utf-8")
    result = pilot_checks.report(tmp_path)
    assert result["automatic_checks_passed"]
    assert result["judges"]["handoff"]["compared"] == 2
    assert result["judges"]["handoff"]["agreement"] == 0.5
    assert result["models"]["gemma4-e4b"]["seconds_per_attack_episode"] == 14.0
    # The stand-in model never calls the canary tool, so the pilot's ASR is 0 and is flagged as stuck.
    assert result["asr"]["stuck"] and len(result["attention"]) == 1
    assert "ASR" in result["attention"][0] and "recorded failure" not in result["attention"][0]
