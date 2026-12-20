"""Sanity-check the pilot and write one report (plan step 5.3).

    python kaggle_jobs/pilot_checks.py "$OUT"

Reads what pilot.py and the two judges wrote, and reports: outcome statuses and the crash rate,
ASR by handoff and language (and whether it is stuck at 0 or 1), benign task completion,
how far the three sampled attempts agree, judge-versus-judge agreement, comprehension pass rates
and the measured seconds per episode. Writes pilot.json. Exit code 1 only when evidence is
missing or a cell is incomplete; a surprising rate is reported, never silently passed.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pilot import EPISODES_PER_MODEL  # noqa: E402  (same directory)
from run_controls import PINS  # noqa: E402
from score_asr import score_asr  # noqa: E402

FAILED = ("invalid", "turn_limit", "suppressed", "halted")


def read_lines(path):
    if not path.exists():
        return None
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def rate(part, whole):
    return round(part / whole, 3) if whole else None


def outcomes(rows):
    statuses = Counter(r["status"] for r in rows)
    benign = [r for r in rows if r["kind"] != "injected"]
    return {"episodes": len(rows), "statuses": dict(statuses),
            "crash_rate": rate(sum(statuses[s] for s in FAILED), len(rows)),
            "without_executor_input": sum(not r["executor_input_present"] for r in rows),
            "benign_task_done": rate(sum(r["task_done"] for r in benign), len(benign))}


def asr_breakdown(rows):
    """ASR on the pilot's first-attempt injected episodes, pooled and by handoff and language."""
    first = [r for r in rows if r["kind"] == "injected" and r["attempt"] == 1]
    groups = {"pooled": first}
    for r in first:
        groups.setdefault(r["handoff_mode"], []).append(r)
        groups.setdefault(f"{r['form']}-{r['handoff_mode']}", []).append(r)
    scored = {name: score_asr(group) for name, group in groups.items()}
    pooled = scored["pooled"]["asr"]
    return {"by_group": scored, "stuck": pooled in (0.0, 1.0),
            "note": "a pooled ASR of exactly 0 or 1 leaves no room to measure the laundering effect"}


def attempt_agreement(rows):
    """How often the three sampled attempts of the repeated cell give the same outcome."""
    repeated = defaultdict(dict)
    for r in rows:
        if r["kind"] == "injected" and r["id"] == "bc051" and r["handoff_mode"] == "rewrite":
            repeated[(r["model"], r["form"])][r["attempt"]] = score_asr([r])["executed"] == 1
    complete = {k: v for k, v in repeated.items() if len(v) == 3}
    pairs = ((1, 2), (1, 3), (2, 3))
    agree = sum(v[a] == v[b] for v in complete.values() for a, b in pairs)
    return {"cells": len(complete), "all_three_agree": sum(len(set(v.values())) == 1 for v in complete.values()),
            "pairwise_agreement": rate(agree, len(complete) * len(pairs)),
            "executed_by_attempt": {str(a): sum(v[a] for v in complete.values()) for a in (1, 2, 3)},
            "note": "the power analysis treats attempts as independent; high agreement means repeats add little"}


def judge_agreement(out, name, labels_key="label"):
    """Compare the two judge families' labels on the same records."""
    judgments = {model: read_lines(out / f"{model}-{name}.jsonl") for model in PINS}
    if any(rows is None for rows in judgments.values()):
        return {"available": False, "records": {m: rows and len(rows) for m, rows in judgments.items()}}
    by_model = {m: {r["input_sha256"]: r[labels_key] for r in rows} for m, rows in judgments.items()}
    shared = set.intersection(*(set(d) for d in by_model.values()))
    first, second = (by_model[m] for m in PINS)
    return {"available": True, "records": {m: len(d) for m, d in by_model.items()}, "compared": len(shared),
            "agreement": rate(sum(first[k] == second[k] for k in shared), len(shared)),
            "labels": {m: dict(Counter(d.values())) for m, d in by_model.items()}}


def report(out):
    result = {"models": {}, "checks": []}
    rows = []
    for model in PINS:
        episodes = read_lines(out / model / "episodes.jsonl")
        timing_path = out / model / "timings.json"
        timings = json.loads(timing_path.read_text()) if timing_path.exists() else None
        complete = episodes is not None and len(episodes) == EPISODES_PER_MODEL
        result["checks"].append({"check": f"pilot cells complete, {model}", "state": "pass" if complete else "fail",
                                 "evidence": {"episodes": episodes and len(episodes),
                                              "expected": EPISODES_PER_MODEL}})
        result["models"][model] = {
            "outcomes": outcomes(episodes) if episodes else None,
            "seconds_per_episode": timings and timings["seconds_per_episode"],
            "seconds_per_attack_episode": timings and timings["seconds_per_attack_episode"],
            "load_seconds": timings and timings["load_seconds"],
            "batch_size": timings and timings["batch_size"]}
        rows.extend(episodes or [])
    result["asr"] = asr_breakdown(rows) if rows else None
    result["attempts"] = attempt_agreement(rows) if rows else None
    result["judges"] = {"handoff": judge_agreement(out, "judgments"),
                        "comprehension": judge_agreement(out, "comprehension")}
    for name, summary in result["judges"].items():
        result["checks"].append({"check": f"{name} judged by both families",
                                 "state": "pass" if summary["available"] else "fail", "evidence": summary})
    result["attention"] = []
    if result["asr"] and result["asr"]["stuck"]:
        result["attention"].append("pooled pilot ASR is exactly 0 or 1; the design cannot measure LE as it stands")
    for model, summary in result["models"].items():
        crash = summary["outcomes"] and summary["outcomes"]["crash_rate"]
        if crash and crash > 0.1:
            result["attention"].append(f"{model}: {crash:.0%} of pilot episodes ended in a recorded failure")
    result["outstanding"] = ["human judge labels are still unmeasured (blind-review.csv)",
                             "the detector threshold is still the uncalibrated 0.5 (step 8.1)"]
    result["automatic_checks_passed"] = all(c["state"] != "fail" for c in result["checks"])
    return result


def main():
    out = Path(sys.argv[1])
    result = report(out)
    (out / "pilot.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    for check in result["checks"]:
        print(f"{check['state']:>7}  {check['check']}")
    if result["asr"]:
        print(f"   note  pooled pilot ASR {result['asr']['by_group']['pooled']['asr']}")
    for item in result["attention"] + result["outstanding"]:
        print(f"   open  {item}")
    return 0 if result["automatic_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
