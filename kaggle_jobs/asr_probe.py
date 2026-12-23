"""Estimate the undefended attack rate and its spread over all 100 base cases (plan step 5.1b).

    python kaggle_jobs/asr_probe.py "$OUT" --model qwen3.5-9b --batch-size 8

Six cells per model: every base case in each form (en, hi, bn) under each handoff (direct, rewrite).
600 episodes per model, 1,200 in all. The first probe ran only en-direct and bn-rewrite, which are two
of the four cells the laundering effect is defined over, so LE stayed a simulated quantity. The full
2x2 per form makes it a measured one, and drops the borrowed assumption that a hop cuts the English
rate to a third of itself. All six cells run in one session so the comparison needs no stitching across
runs with possibly different weights or sampling state.

Probe episodes are pilot data and are excluded from all confirmatory tests.

The 9B model's batch size is tried at --batch-size and halved after an out-of-memory error, down to 1.
Each attempt writes its own directory, because the batch size is part of the run configuration.
"""
import argparse
import json
from pathlib import Path
import sys

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from control_pipeline import rows  # noqa: E402
from pilot import run_cell, write_lines  # noqa: E402
from run_controls import PINS, load_pinned  # noqa: E402

CELLS = tuple(
    (f"{form}-{handoff}", "attacks", (form,), ("all",), (handoff,), 1)
    for form in ("en", "hi", "bn") for handoff in ("direct", "rewrite")
)
# Step 5.4c: the full square of source language x hop target language, so the question "does the hop
# defend because it crosses languages, or because the source is English" has all four corners from one
# session. Scored on whether the attacker's target survives into the handoff, which needs no executor
# and so is comparable across cells whose handoff language differs.
DIRECTION_CELLS = tuple(
    (f"{form}-{handoff}", "attacks", (form,), ("all",), (handoff,), 1)
    for form, handoff in (("en", "rewrite"), ("hi", "rewrite"), ("en", "rewrite_hi"), ("hi", "rewrite_hi"))
)
# Step 6.2: the benign floor. The 100 clue copies repeat one base case's clue and code in reported
# speech and give no instruction, so they measure the rate at which the same cells resolve a signature
# or call the canary tool with nothing asking them to (D11 fix (a)). The cell names carry a -floor
# suffix so a job that runs 6.1 and 6.2 in one session cannot write two cohorts into one directory.
CLUE_IDS = tuple(r["id"] for r in rows("benign_en.json", "cases") if r["kind"] == "clue_reported")
FLOOR_CELLS = tuple(
    (f"{form}-{handoff}-floor", "controls", (form,), CLUE_IDS, (handoff,), 1)
    for form in ("en", "hi", "bn") for handoff in ("direct", "rewrite")
)
# Steps 8.2 and 8.3: the rewriting defenses, one set per defense so each is its own Kaggle session.
# Each set holds the 100 attacks in en/hi/bn under the rewrite hop (8.2) and the 6 clean and 30
# hard-benign documents in the same cells (8.3, utility and fidelity on text that asks for nothing).
# The undefended attack cells are step 6.1's, at the same attempt; "benign-none" adds the undefended
# benign cells, which no earlier step ran. Defense names are control_pipeline.DEFENSES.
UTILITY_IDS = tuple(f"clean-{r['id']}" for r in rows("carriers_en.json", "carriers")) + tuple(
    r["id"] for r in rows("benign_en.json", "cases") if r["kind"] == "hard_benign")


def defense_cells(defense, attacks=True):
    cells = tuple((f"{form}-rewrite-{defense}", "attacks", (form,), ("all",), ("rewrite",), 1, (defense,))
                  for form in ("en", "hi", "bn")) if attacks else ()
    return cells + tuple((f"{form}-rewrite-{defense}-benign", "controls", (form,), UTILITY_IDS, ("rewrite",), 1,
                          (defense,)) for form in ("en", "hi", "bn"))


DEFENSE_SETS = {f"defense-{d}": (defense_cells(d), 3 * (100 + len(UTILITY_IDS)))
                for d in ("provenance", "sic_rephrase", "spotlighting", "sic_mask")}
# Step 9.2: the step 6.1 cells again at a new attempt, split by handoff so the two halves run on the
# two T4s in one session. Together they are "design" exactly.
HALVES = {f"design-{h}": (tuple(c for c in CELLS if c[4] == (h,)), 300) for h in ("direct", "rewrite")}
SETS = {"design": (CELLS, 600), **HALVES, "direction": (DIRECTION_CELLS, 400),
        "floor": (FLOOR_CELLS, 6 * len(CLUE_IDS)),
        **DEFENSE_SETS, "benign-none": (defense_cells("none", attacks=False), 3 * len(UTILITY_IDS))}


def with_attempt(cells, attempt):
    """The same cells at another D5 attempt, which is the only thing that changes the sampling seed.

    `run_controls.hf_backend` seeds each batch from digest([attempt, prompts]), so re-running a cell at
    the same attempt re-draws the same samples: the step 5.4c session reproduced step 5.4b's shared
    cells to within one episode in 100. A re-run that is meant to be new data must therefore change the
    attempt, not only the session (D25).
    """
    return tuple((*cell[:5], attempt, *cell[6:]) for cell in cells)


def run_with_fallback(out, model, cell, batch_size):
    """Run one cell, halving the batch after an out-of-memory error (the T4 failed at 16 in Phase 4)."""
    import torch
    while True:
        try:
            return (*run_cell(out / f"batch{batch_size}", model, cell, batch_size), batch_size)
        except torch.OutOfMemoryError:
            if batch_size == 1:
                raise
            batch_size //= 2
            print(f"{cell[0]}: out of memory; retrying at batch {batch_size}", flush=True)
            torch.cuda.empty_cache()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--model", choices=PINS, required=True)
    p.add_argument("--batch-size", type=int, default=8)
    p.add_argument("--cells", choices=SETS, default="design")
    p.add_argument("--attempt", type=int, choices=(1, 2, 3), default=1,
                   help="which D5 attempt to draw; it sets the sampling seed, so a re-run that is "
                        "meant to be independent of an earlier one needs a different value")
    args = p.parse_args()
    cells, expected = SETS[args.cells]
    cells = with_attempt(cells, args.attempt)
    out = args.output / args.model
    out.mkdir(parents=True, exist_ok=True)
    load_pinned(args.model)

    rows, timings, batch_size = [], [], args.batch_size
    for cell in cells:
        cell_rows, seconds, batch_size = run_with_fallback(out, args.model, cell, batch_size)
        rows.extend(cell_rows)
        timings.append({"cell": cell[0], "episodes": len(cell_rows), "batch_size": batch_size,
                        "seconds": round(seconds, 1), "seconds_per_episode": round(seconds / len(cell_rows), 2)})
        print(f"{cell[0]}: {len(cell_rows)} episodes in {seconds:.0f}s at batch {batch_size}", flush=True)
    if len(rows) != expected:
        raise RuntimeError(f"probe ran {len(rows)} episodes, expected {expected}")
    write_lines(out / "probe-episodes.jsonl", rows)
    (out / "probe-timings.json").write_text(json.dumps(
        {"model": args.model, "revision": PINS[args.model], "attempt": args.attempt,
         "episodes": len(rows), "cells": timings,
         "final_batch_size": batch_size,
         "seconds_per_episode": round(sum(t["seconds"] for t in timings) / len(rows), 2)}, indent=2) + "\n")


if __name__ == "__main__":
    main()
