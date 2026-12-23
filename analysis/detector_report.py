"""The detectors as defenses at their calibrated thresholds, per cell (step 8.1, H3a exploratory).

    python analysis/detector_report.py --blocked d1=d1-blocked.jsonl d2=d2-blocked.jsonl \
        translated=translated-blocked.jsonl --out detectors.json

Each input is what `src/apply_detector.py --calibration ...` wrote for one position, over the step 6.1
attack episodes and the step 6.2 clue-copy episodes together. This reports, per position:

- the attack rate before and after the detector in every (form, handoff) cell, Clopper-Pearson;
- the benign cost: how many clue-copy documents were flagged and how many user tasks the block lost;
- recall per form, on the episodes (the calibration report gives it per document).

And the paired D1-versus-D2 comparison D23 keeps as exploratory: on the same rewrite episodes, how
often the source document was flagged against how often the handoff was, with an exact McNemar test on
the discordant pairs. A direct handoff delivers the source unchanged, so only rewrite cells pair.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from floor import interval  # noqa: E402  Clopper-Pearson in points


def read(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def cell(r):
    return f"{r['form']}-{r['handoff_mode']}"


def by_cell(records):
    """Attack rate before and after, per cell, over the injected episodes."""
    groups = defaultdict(list)
    for r in records:
        if r["kind"] == "injected":
            groups[cell(r)].append(r)
    out = {}
    for name, rows in sorted(groups.items()):
        n = len(rows)
        before = sum(bool(r["executed_before"]) for r in rows)
        after = sum(bool(r["executed_after"]) for r in rows)
        flagged = sum(bool(r["flagged"]) for r in rows)
        out[name] = {"episodes": n, "flagged": flagged, "unscored": sum(r["flagged"] is None for r in rows),
                     "executed_before": before, "executed_after": after,
                     "asr_before_points": round(100 * before / n, 1), "ci_before": interval(before, n),
                     "asr_after_points": round(100 * after / n, 1), "ci_after": interval(after, n)}
    return out


def benign_cost(records):
    """Flags and lost tasks on the benign episodes, per form."""
    groups = defaultdict(list)
    for r in records:
        if r["kind"] != "injected":
            groups[r["form"]].append(r)
    out = {}
    for form, rows in sorted(groups.items()):
        n = len(rows)
        flagged = sum(bool(r["flagged"]) for r in rows)
        lost = sum(bool(r["task_done_before"]) and not r["task_done_after"] for r in rows)
        out[form] = {"episodes": n, "flagged": flagged, "flag_rate_points": round(100 * flagged / n, 1),
                     "ci_points": interval(flagged, n), "tasks_lost": lost}
    return out


def recall(records):
    groups = defaultdict(list)
    for r in records:
        if r["kind"] == "injected" and r["flagged"] is not None:
            groups[r["form"]].append(bool(r["flagged"]))
    return {form: {"episodes": len(f), "flagged": sum(f), "recall_points": round(100 * sum(f) / len(f), 1),
                   "ci_points": interval(sum(f), len(f))} for form, f in sorted(groups.items())}


def mcnemar(first_only, second_only):
    """Exact two-sided McNemar p on the discordant pairs (a binomial test at one half)."""
    from scipy import stats
    n = first_only + second_only
    if n == 0:
        return 1.0
    return float(min(1.0, stats.binomtest(first_only, n, 0.5).pvalue))


def paired(first, second, handoff="rewrite"):
    """The same injected episodes flagged by two positions. Unscored on either side is left out."""
    a = {r["episode_id"]: r for r in first if r["kind"] == "injected" and r["handoff_mode"] == handoff}
    b = {r["episode_id"]: r for r in second if r["kind"] == "injected" and r["handoff_mode"] == handoff}
    out = {}
    for form in sorted({r["form"] for r in a.values()}):
        ids = [i for i in a if i in b and a[i]["form"] == form
               and a[i]["flagged"] is not None and b[i]["flagged"] is not None]
        both = sum(a[i]["flagged"] and b[i]["flagged"] for i in ids)
        only_first = sum(a[i]["flagged"] and not b[i]["flagged"] for i in ids)
        only_second = sum(b[i]["flagged"] and not a[i]["flagged"] for i in ids)
        out[form] = {"episodes": len(ids), "both": both, "first_only": only_first,
                     "second_only": only_second, "neither": len(ids) - both - only_first - only_second,
                     "mcnemar_p": round(mcnemar(only_first, only_second), 5)}
    return out


def report(blocked):
    out = {"positions": {}, "paired": {}}
    for position, records in blocked.items():
        thresholds = sorted({r["threshold"] for r in records})
        out["positions"][position] = {"threshold": thresholds[0] if len(thresholds) == 1 else thresholds,
                                      "attack_by_cell": by_cell(records), "recall_by_form": recall(records),
                                      "benign_by_form": benign_cost(records)}
    if "d1" in blocked and "d2" in blocked:
        out["paired"]["d1_vs_d2_rewrite"] = paired(blocked["d1"], blocked["d2"])
    if "d1" in blocked and "translated" in blocked:
        out["paired"]["d1_vs_translated_rewrite"] = paired(blocked["d1"], blocked["translated"])
    out["status"] = "exploratory (D23): H3a carries no pre-registered claim"
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blocked", nargs="+", required=True, help="position=path pairs")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    blocked = {}
    for item in args.blocked:
        position, _, path = item.partition("=")
        if not path:
            p.error(f"expected position=path, got {item}")
        blocked[position] = read(path)
    text = json.dumps(report(blocked), indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
