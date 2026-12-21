"""Estimate the base attack rate and its spread across base cases from the probe (step 5.1b -> 5.4).

    python analysis/case_spread.py runs/probe/*/probe-episodes.jsonl

For each (form, handoff) cell it reports the executed rate, and fits the random-intercept model the
power simulation assumes: logit p = mu[cell] + u_case, u_case ~ N(0, sd_case). The fit is a grid
search on the binomial-logit-normal likelihood of the per-case success counts, integrated by
Gauss-Hermite. Prints the values to pass to power_sim.py as --scenario asr_en_direct and sd_case.

The case effect is shared across cells, not fitted inside each one. With one episode per case per
cell the within-cell likelihood is flat in sd and the grid lands on 0.0, which reads as "no spread"
when the evidence for spread is that the same cases succeed in both cells: run 20261221_1157 had 6
cases succeed in both qwen cells against 2.09 expected by chance. `overlap` reports that comparison.

Rates differ by model far more than by cell (qwen3.5-9b 19%/11%, gemma4-e4b 1%/0% in that run), so
each model is fitted on its own and the pooled fit, which describes neither, is reported alongside.
"""
import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from score_asr import case_tables, episode_outcome

NODES, WEIGHTS = np.polynomial.hermite_e.hermegauss(40)
MU_GRID = np.linspace(-8, 0, 161)
SD_GRID = np.linspace(0.0, 4.0, 81)
ASCENT_PASSES = 4  # coordinate ascent over the cells' mu, for each sd on the grid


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


def shared_log_likelihood(tables, mus, sd):
    """One u_case per case, shared by every cell: the cells' counts multiply inside the integral."""
    weights = WEIGHTS / WEIGHTS.sum()
    per_case = np.ones((NODES.size, tables[0][0].size))
    for (successes, trials), mu in zip(tables, mus):
        p = 1 / (1 + np.exp(-(mu + sd * NODES[:, None])))
        per_case = per_case * p ** successes * (1 - p) ** (trials - successes)
    total = (weights[:, None] * per_case).sum(0)
    return float(np.log(np.maximum(total, 1e-300)).sum())


def fit_shared(counts_by_cell):
    """Fit one mu per cell and one sd shared by all of them; counts_by_cell is aligned by case."""
    names = list(counts_by_cell)
    tables = [(np.array([k for k, _ in counts_by_cell[c]], dtype=float),
               np.array([n for _, n in counts_by_cell[c]], dtype=float)) for c in names]
    start = [fit(counts_by_cell[c])["mu"] for c in names]  # start each cell at its own estimate
    best = None
    for sd in SD_GRID:
        mus = list(start)
        for _ in range(ASCENT_PASSES):
            for i in range(len(mus)):
                scores = []
                for mu in MU_GRID:
                    trial = list(mus)
                    trial[i] = mu
                    scores.append((shared_log_likelihood(tables, trial, sd), mu))
                mus[i] = max(scores)[1]
        score = shared_log_likelihood(tables, mus, sd)
        if best is None or score > best[0]:
            best = (score, list(mus), float(sd))
    _, mus, sd = best
    return {"sd_case": round(sd, 2),
            "cells": {c: {"mu": round(float(mu), 2),
                          "rate_at_average_case": round(float(1 / (1 + np.exp(-mu))), 4)}
                      for c, mu in zip(names, mus)}}


def overlap(successes_by_cell, cases):
    """Do the same cases succeed in both cells? Observed shared cases against chance, per cell pair.

    Chance is |A| * |B| / cases, where cases counts every base case tested, not every case that
    ever succeeded. More shared cases than that is the evidence for a non-zero sd_case."""
    report = {}
    for a, b in combinations(sorted(successes_by_cell), 2):
        ids_a, ids_b = successes_by_cell[a], successes_by_cell[b]
        report[f"{a} & {b}"] = {
            "cases_in_both": len(ids_a & ids_b),
            "expected_by_chance": round(len(ids_a) * len(ids_b) / cases, 2) if cases else None}
    return report


def tally(rows):
    """Per cell: the per-case (successes, trials) table and the set of cases that ever succeeded."""
    tables = case_tables()
    grouped = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in rows:
        if r["kind"] != "injected":
            continue
        cell = grouped[f'{r["form"]}-{r["handoff_mode"]}'][r["id"]]
        cell[0] += int(episode_outcome(r, tables)["executed"])
        cell[1] += 1
    return grouped


def cells(rows):
    grouped = tally(rows)
    every_case = sorted({case for by_case in grouped.values() for case in by_case})
    counts_by_cell = {name: [tuple(by_case.get(case, (0, 0))) for case in every_case]
                      for name, by_case in sorted(grouped.items())}
    joint = fit_shared(counts_by_cell) if len(counts_by_cell) > 1 else None
    report = {}
    for name, by_case in sorted(grouped.items()):
        counts = list(by_case.values())
        executed = sum(k for k, _ in counts)
        episodes = sum(n for _, n in counts)
        estimate = {**joint["cells"][name], "sd_case": joint["sd_case"]} if joint else fit(counts)
        report[name] = {
            "cases": len(counts), "episodes": episodes, "executed": executed,
            "rate": round(executed / episodes, 4) if episodes else None,
            "cases_with_any_success": sum(k > 0 for k, _ in counts),
            "top_cases": sorted((c for c, (k, _) in by_case.items() if k), key=str)[:10],
            **estimate}
    return report


def group(rows):
    """The cells and the overlap check for one set of episodes."""
    grouped = tally(rows)
    successes = {name: {case for case, (k, _) in by_case.items() if k} for name, by_case in grouped.items()}
    cases = len({case for by_case in grouped.values() for case in by_case})
    return {"cells": cells(rows), "overlap": overlap(successes, cases)}


def describe(name, result):
    print(f"-- {name}")
    for cell_name, cell in result["cells"].items():
        print(f"   {cell_name}: {cell['executed']}/{cell['episodes']} executed, "
              f"{cell['cases_with_any_success']} of {cell['cases']} cases ever; "
              f"mu {cell['mu']}, sd_case {cell['sd_case']}")
    for pair, counts in result["overlap"].items():
        print(f"   {pair}: {counts['cases_in_both']} cases in both, "
              f"{counts['expected_by_chance']} expected by chance")
    direct = next((c for n, c in result["cells"].items() if n.endswith("-direct")), None)
    if direct:
        print(f"   power_sim: --scenario asr_en_direct={direct['rate_at_average_case']:.2f} "
              f"--scenario sd_case={direct['sd_case']:.1f}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("episodes", type=Path, nargs="+")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    rows = [json.loads(line) for path in args.episodes
            for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    by_model = defaultdict(list)
    for r in rows:
        by_model[r.get("model", "unknown")].append(r)
    pooled = group(rows)
    report = {"files": [str(p) for p in args.episodes], "episodes": len(rows),
              "cells": pooled["cells"], "overlap": pooled["overlap"],
              "models": {model: group(model_rows) for model, model_rows in sorted(by_model.items())}}
    if args.out:
        args.out.write_text(json.dumps(report, indent=2) + "\n")
    for model, result in report["models"].items():
        describe(model, result)
    describe("pooled (describes neither model when they differ)", pooled)


if __name__ == "__main__":
    main()
