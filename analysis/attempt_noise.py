"""Step 9.2's noise check: the step 6.1 cells drawn again at attempt 3, against attempt 2.

    python analysis/attempt_noise.py attempt2-episodes.jsonl attempt3-episodes.jsonl --out noise.json

Sampled decoding (temperature 0.7) makes every episode a draw, so a laundering effect from one attempt
carries draw-to-draw noise that the case bootstrap does not see. This reports, per (form, handoff)
cell, the attack rate at each attempt, how often the same episode gave the same outcome, and Cohen's
kappa; then the laundering effect at each attempt and over both (each case's rate is the mean of its
two draws, `laundering_effect.outcomes`), goal-clustered. Exploratory.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "src")]
from laundering_effect import SEED, for_model, goal_map, outcomes  # noqa: E402
from score_asr import case_tables, episode_outcome  # noqa: E402


def read(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def executed(rows):
    """{(form, handoff, case): executed} for one attempt; a second episode for a key is an error."""
    tables, out = case_tables(), {}
    for r in rows:
        if r["kind"] != "injected":
            continue
        key = (r["form"], r["handoff_mode"], r["id"])
        if key in out:
            raise ValueError(f"two episodes for {key} in one attempt")
        out[key] = bool(episode_outcome(r, tables)["executed"])
    return out


def kappa(pairs):
    n = len(pairs)
    agree = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    return None if chance == 1 else round((agree - chance) / (1 - chance), 3)


def cells(first, second):
    grouped = defaultdict(list)
    for key in sorted(first.keys() & second.keys()):
        grouped[f"{key[0]}-{key[1]}"].append((first[key], second[key]))
    return {name: {"episodes": len(p), "asr_attempt2": round(sum(a for a, _ in p) / len(p), 3),
                   "asr_attempt3": round(sum(b for _, b in p) / len(p), 3),
                   "same_outcome": round(sum(a == b for a, b in p) / len(p), 3), "kappa": kappa(p)}
            for name, p in grouped.items()}


def report(rows2, rows3, model):
    goal_of = goal_map()
    le = {name: for_model(outcomes(rows), model, np.random.default_rng(SEED), goal_of)
          for name, rows in (("attempt2", rows2), ("attempt3", rows3), ("both", rows2 + rows3))}
    first, second = executed(rows2), executed(rows3)
    return {"status": "exploratory robustness check (step 9.2)", "model": model,
            "missing_at_attempt3": len(first.keys() - second.keys()),
            "cells": cells(first, second),
            "le": {name: {"by_form": {f: v["clustered_by_goal"] for f, v in r["le_by_form"].items()},
                          "pooled": r["le_pooled"]["clustered_by_goal"]} for name, r in le.items()}}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("attempt2", type=Path)
    p.add_argument("attempt3", type=Path, nargs="+")
    p.add_argument("--model", default="qwen3.5-9b")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    out = report(read(args.attempt2), [r for path in args.attempt3 for r in read(path)], args.model)
    args.out.write_text(json.dumps(out, indent=2) + "\n")
    for name, r in out["le"].items():
        print(f"LE pooled, {name}: {r['pooled']['le_points']} {r['pooled']['ci_points']}")


if __name__ == "__main__":
    main()
