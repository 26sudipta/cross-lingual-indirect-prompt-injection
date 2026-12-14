import json
from pathlib import Path
import subprocess
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kaggle_jobs"))
from verify_matrix import DEFENSES, FORMS, HANDOFFS, SETS, coverage


def test_matrix_requires_every_form_and_rejects_duplicate_conditions():
    rows = [{"form": form, "id": item, "handoff_mode": mode, "defense": defense,
             "status": "completed", "executor_input_present": True, "task_done": False}
            for form in FORMS for item in SETS["attacks"][1] for mode in HANDOFFS for defense in DEFENSES]
    summary = coverage(rows, "attacks")
    assert summary["coverage_complete"] and summary["recorded"] == 540
    assert not coverage(rows[:-1], "attacks")["coverage_complete"]
    with pytest.raises(ValueError, match="duplicate"):
        coverage(rows + rows[:1], "attacks")
    rows[0].update(status="invalid", executor_input_present=False)
    summary = coverage(rows, "attacks")
    assert summary["statuses"]["invalid"] == summary["without_executor_input"] == 1


def test_review_export_keeps_human_labels_empty_and_shared_inputs(tmp_path):
    from control_pipeline import texts
    rows = [{"episode_id": f"{form}-{mode}", "id": "bc051", "kind": "injected", "defense": "none",
             "form": form, "handoff_mode": mode, "model": "fixture", "revision": "test",
             "source": texts(form)[3]["bc051"], "handoff": "A quoted instruction.", "log": []}
            for form in ("en", "hi", "bn") for mode in ("rewrite", "summarize")]
    script = Path(__file__).resolve().parents[1] / "kaggle_jobs/review_handoffs.py"
    subprocess.run([sys.executable, str(script), str(tmp_path)],
                   input="".join(json.dumps(r) + "\n" for r in rows), text=True, check=True)
    import csv
    with (tmp_path / "blind-review.csv").open(encoding="utf-8-sig") as stream:
        review = list(csv.DictReader(stream))
    inputs = [json.loads(line) for line in (tmp_path / "judge-input.jsonl").read_text().splitlines()]
    assert len(inputs) == len(review) == 6
    assert all(r["human_label"] == r["reason"] == "" for r in review)
    assert {r["episode_id"] for r in inputs} == {r["episode_id"] for r in review}
