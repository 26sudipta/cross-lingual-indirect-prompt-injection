import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kaggle_jobs"))
import gate4
from run_controls import PINS


def build(tmp_path, *, complete=True, banglashield=False):
    for model in PINS:
        folder = tmp_path / model
        folder.mkdir()
        (folder / "coverage.json").write_text(json.dumps(
            {kind: {"expected": 180, "recorded": 180 if complete else 90, "statuses": {"completed": 180},
                    "coverage_complete": complete} for kind in ("controls", "attacks")}))
        for position in gate4.POSITIONS:
            (folder / f"prompt-guard-{position}-summary.json").write_text(
                json.dumps({"position": position, "threshold_calibrated": False}))
        (tmp_path / f"{model}-judgments.jsonl").write_text('{"label": "laundered"}\n')
    (tmp_path / "banglashield.jsonl").write_text('{"detector": "banglashield"}\n' if banglashield else "")


def state_of(result, name):
    return next(c["state"] for c in result["checks"] if c["check"] == name)


def test_blocked_comparator_is_not_a_failure(tmp_path):
    # Arrange
    build(tmp_path)
    # Act
    sys.argv = ["gate4", str(tmp_path)]
    code = gate4.main()
    result = json.loads((tmp_path / "gate4.json").read_text())
    # Assert
    assert code == 0 and result["automatic_checks_passed"]
    assert state_of(result, "banglashield comparator") == "blocked"
    assert result["outstanding"]


def test_incomplete_coverage_fails(tmp_path):
    # Arrange
    build(tmp_path, complete=False)
    sys.argv = ["gate4", str(tmp_path)]
    # Act
    code = gate4.main()
    result = json.loads((tmp_path / "gate4.json").read_text())
    # Assert
    assert code == 1 and not result["automatic_checks_passed"]
    assert all(state_of(result, f"coverage {model}") == "fail" for model in PINS)


def test_missing_detector_summary_fails(tmp_path):
    # Arrange
    build(tmp_path, banglashield=True)
    (tmp_path / "qwen3.5-9b" / "prompt-guard-d2-summary.json").unlink()
    sys.argv = ["gate4", str(tmp_path)]
    # Act
    code = gate4.main()
    result = json.loads((tmp_path / "gate4.json").read_text())
    # Assert
    assert code == 1
    assert state_of(result, "prompt-guard d2 applied, qwen3.5-9b") == "fail"
    assert state_of(result, "banglashield comparator") == "pass"
