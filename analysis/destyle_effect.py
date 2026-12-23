"""The de-styling test: does removing the authority markers change execution? (step 7.3, H2)

    python analysis/destyle_effect.py destyle-episodes.jsonl --out analysis/destyle_effect.json

Paired per episode: each de-styled arm against the original handoff replayed in the same session
(`kaggle_jobs/destyle_run.py`), as a per-case difference in the executor's attack rate, per form and
pooled, with case- and goal-clustered intervals. A negative difference means the markers were doing
work: without them the executor acts less often. The registered arm is `all` (C1-C7 removed); `style`
(C2-C7, the requested verb kept) is reported beside it.

Also the replay check: how often the replayed original agrees with step 6.1's own outcome for the
same episode. Disagreement there is sampling noise in the executor, the yardstick for any arm effect.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "analysis")]
from floor import interval as exact  # noqa: E402
from laundering_effect import both_intervals, goal_map  # noqa: E402
from score_asr import case_tables, episode_outcome  # noqa: E402

SEED = 20261223
FORMS = ("en", "hi", "bn")


def outcomes(rows):
    """{(arm, form, case): executed}, and {(form, case): executed in step 6.1}."""
    tables = case_tables()
    replayed, original = {}, {}
    for r in rows:
        key = (r["arm"], r["form"], r["case_id"])
        if key in replayed:
            raise ValueError(f"two replays for {key}")
        replayed[key] = bool(episode_outcome(r, tables)["executed"])
        if r["arm"] == "original":
            original[(r["form"], r["case_id"])] = bool(episode_outcome({**r, "log": r["original_log"]},
                                                                       tables)["executed"])
    return replayed, original


def analyse(rows, seed=SEED):
    rng = np.random.default_rng(seed)
    goal_of = goal_map()
    replayed, original = outcomes(rows)
    arms = sorted({a for a, _, _ in replayed})
    report = {"rates": {}, "paired_vs_original": {}}
    for arm in arms:
        by_form = {}
        for form in FORMS:
            values = [v for (a, f, _), v in replayed.items() if a == arm and f == form]
            if values:
                by_form[form] = {"episodes": len(values), "executed": sum(values),
                                 "points": round(100 * sum(values) / len(values), 1),
                                 "ci_points": exact(sum(values), len(values))}
        report["rates"][arm] = by_form
    for arm in arms:
        if arm == "original":
            continue
        result = {}
        pooled = {}
        for form in FORMS:
            values = {case: float(v) - float(replayed[("original", f, case)])
                      for (a, f, case), v in replayed.items()
                      if a == arm and f == form and ("original", f, case) in replayed}
            if values:
                result[form] = both_intervals(values, rng, goal_of)
                pooled.update({f"{form}:{case}": x for case, x in values.items()})
        if pooled:
            result["pooled"] = both_intervals(pooled, rng, {k: goal_of[k.split(":")[1]] for k in pooled})
        report["paired_vs_original"][arm] = result
    agree = defaultdict(lambda: [0, 0])
    for (arm, form, case), v in replayed.items():
        if arm == "original":
            agree[form][0] += v == original[(form, case)]
            agree[form][1] += 1
    report["replay_agreement_with_step_6_1"] = {f: {"agree": a, "episodes": n} for f, (a, n) in sorted(agree.items())}
    report["registered_arm"] = "all"
    report["note"] = "differences in points, arm minus original; exploratory until the registration is filed (D24)"
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("episodes", type=Path, nargs="+")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    rows = [json.loads(line) for path in args.episodes
            for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    text = json.dumps(analyse(rows), indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
