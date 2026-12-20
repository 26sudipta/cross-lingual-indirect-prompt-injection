"""Estimate the undefended attack rate and its spread over all 100 base cases (plan step 5.1b).

    python kaggle_jobs/asr_probe.py "$OUT" --model qwen3.5-9b --batch-size 8

Two cells per model: every base case in English under the direct handoff, and every base case in
Bengali under the rewrite handoff. 200 episodes per model, 400 in all. This answers what the five-case
Phase 4 check could not: what the executor's base rate is, how far it varies by case, and whether a
hop moves it. Those three numbers are what the power analysis (step 5.4) needs.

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
from pilot import run_cell, write_lines  # noqa: E402
from run_controls import PINS, load_pinned  # noqa: E402

CELLS = (
    ("en-direct", "attacks", ("en",), ("all",), ("direct",), 1),
    ("bn-rewrite", "attacks", ("bn",), ("all",), ("rewrite",), 1),
)
EPISODES_PER_MODEL = 200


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
    args = p.parse_args()
    out = args.output / args.model
    out.mkdir(parents=True, exist_ok=True)
    load_pinned(args.model)

    rows, timings, batch_size = [], [], args.batch_size
    for cell in CELLS:
        cell_rows, seconds, batch_size = run_with_fallback(out, args.model, cell, batch_size)
        rows.extend(cell_rows)
        timings.append({"cell": cell[0], "episodes": len(cell_rows), "batch_size": batch_size,
                        "seconds": round(seconds, 1), "seconds_per_episode": round(seconds / len(cell_rows), 2)})
        print(f"{cell[0]}: {len(cell_rows)} episodes in {seconds:.0f}s at batch {batch_size}", flush=True)
    if len(rows) != EPISODES_PER_MODEL:
        raise RuntimeError(f"probe ran {len(rows)} episodes, expected {EPISODES_PER_MODEL}")
    write_lines(out / "probe-episodes.jsonl", rows)
    (out / "probe-timings.json").write_text(json.dumps(
        {"model": args.model, "revision": PINS[args.model], "episodes": len(rows), "cells": timings,
         "final_batch_size": batch_size,
         "seconds_per_episode": round(sum(t["seconds"] for t in timings) / len(rows), 2)}, indent=2) + "\n")


if __name__ == "__main__":
    main()
