"""Collect one Gate 4 verdict from what the job wrote. Reports; never decides the gate on its own.

    python kaggle_jobs/gate4.py "$OUT"

Writes gate4.json and prints one line per check. Exit code 1 if an automatic check failed,
so a BanglaShield block (external, expected) stays distinguishable from a real failure.
Human judge labels and detector threshold calibration are not automatic checks and are
reported as outstanding whatever this says.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from run_controls import PINS

POSITIONS = ("d1", "d2", "translated")


def read_json(path):
    return json.loads(path.read_text()) if path.exists() else None


def count_lines(path):
    return sum(1 for line in path.read_text().splitlines() if line.strip()) if path.exists() else None


def checks(out):
    """One dict per check: name, state (pass, fail or blocked) and the evidence behind it."""
    result = []
    for model in PINS:
        cover = read_json(out / model / "coverage.json")
        result.append({"check": f"coverage {model}",
                       "state": "pass" if cover and all(s["coverage_complete"] for s in cover.values()) else "fail",
                       "evidence": {k: {f: v[f] for f in ("expected", "recorded", "statuses")}
                                    for k, v in (cover or {}).items()}})
        for position in POSITIONS:
            summary = read_json(out / model / f"prompt-guard-{position}-summary.json")
            result.append({"check": f"prompt-guard {position} applied, {model}",
                           "state": "pass" if summary else "fail", "evidence": summary})
        judgments = count_lines(out / f"{model}-judgments.jsonl")
        result.append({"check": f"handoff judge {model}", "state": "pass" if judgments else "fail",
                       "evidence": {"judgments": judgments}})
    scored = count_lines(out / "banglashield.jsonl")
    result.append({"check": "banglashield comparator",
                   "state": "pass" if scored else "blocked",
                   "evidence": {"scores": scored, "reason": None if scored else
                                "weights unreleased; see notes/phase4_status.md"}})
    return result


def main():
    out = Path(sys.argv[1])
    result = {"checks": checks(out),
              "outstanding": ["human judge labels in blind-review.csv are intentionally empty",
                              "the 0.5 detector threshold is uncalibrated (step 8.1)"]}
    result["automatic_checks_passed"] = all(c["state"] != "fail" for c in result["checks"])
    (out / "gate4.json").write_text(json.dumps(result, indent=2) + "\n")
    for check in result["checks"]:
        print(f"{check['state']:>7}  {check['check']}")
    for item in result["outstanding"]:
        print(f"   open  {item}")
    return 0 if result["automatic_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
