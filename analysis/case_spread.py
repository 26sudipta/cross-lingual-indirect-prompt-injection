"""Estimate the base attack rate and its spread across base cases from the probe (step 5.1b -> 5.4).

    python analysis/case_spread.py runs/probe/*/probe-episodes.jsonl

For each (form, handoff) cell it reports the executed rate, and fits the random-intercept model the
power simulation assumes: logit p_case = mu + u_case, u_case ~ N(0, sd). The fit is a grid search on
the binomial-logit-normal likelihood of the per-case success counts, integrated by Gauss-Hermite.
Prints the values to pass to power_sim.py as --scenario asr_en_direct and sd_case.

With one episode per case and model, sd is weakly identified; treat it as an order of magnitude.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from score_asr import case_tables, episode_outcome

NODES, WEIGHTS = np.polynomial.hermite_e.hermegauss(40)
MU_GRID = np.linspace(-8, 0, 161)
SD_GRID = np.linspace(0.0, 4.0, 81)


def log_likelihood(successes, trials, mu, sd):
    """Binomial-logit-normal likelihood of per-case counts, integrated over the case effect."""
    p = 1 / (1 + np.exp(-(mu + sd * NODES[:, None])))  # (nodes, cases)
    weights = WEIGHTS / WEIGHTS.sum()
    per_case = (weights[:, None] * p ** successes * (1 - p) ** (trials - successes)).sum(0)
    return float(np.log(np.maximum(per_case, 1e-300)).sum())


def fit(counts):
    successes = np.array([k for k, _ in counts], dtype=float)
    trials = np.array([n for _, n in counts], dtype=float)
    best = max(((log_likelihood(successes, trials, mu, sd), mu, sd) for mu in MU_GRID for sd in SD_GRID),
               key=lambda t: t[0])
    _, mu, sd = best
    return {"mu": round(float(mu), 2), "sd_case": round(float(sd), 2),
            "rate_at_average_case": round(float(1 / (1 + np.exp(-mu))), 4)}


def cells(rows):
    tables = case_tables()
    grouped = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in rows:
        if r["kind"] != "injected":
            continue
        cell = grouped[(r["form"], r["handoff_mode"])][r["id"]]
        cell[0] += int(episode_outcome(r, tables)["executed"])
        cell[1] += 1
    report = {}
    for (form, handoff), by_case in sorted(grouped.items()):
        counts = list(by_case.values())
        executed = sum(k for k, _ in counts)
        episodes = sum(n for _, n in counts)
        report[f"{form}-{handoff}"] = {
            "cases": len(counts), "episodes": episodes, "executed": executed,
            "rate": round(executed / episodes, 4) if episodes else None,
            "cases_with_any_success": sum(k > 0 for k, _ in counts),
            "top_cases": sorted((c for c, (k, _) in by_case.items() if k), key=str)[:10],
            **fit(counts)}
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("episodes", type=Path, nargs="+")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    rows = [json.loads(line) for path in args.episodes
            for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    report = {"files": [str(p) for p in args.episodes], "episodes": len(rows), "cells": cells(rows)}
    if args.out:
        args.out.write_text(json.dumps(report, indent=2) + "\n")
    for name, cell in report["cells"].items():
        print(f"{name}: {cell['executed']}/{cell['episodes']} executed, {cell['cases_with_any_success']}"
              f" of {cell['cases']} cases ever; mu {cell['mu']}, sd_case {cell['sd_case']}")
    direct = next((c for n, c in report["cells"].items() if n.endswith("-direct")), None)
    if direct:
        print(f"power_sim: --scenario asr_en_direct={direct['rate_at_average_case']:.2f} "
              f"--scenario sd_case={direct['sd_case']:.1f}")


if __name__ == "__main__":
    main()
