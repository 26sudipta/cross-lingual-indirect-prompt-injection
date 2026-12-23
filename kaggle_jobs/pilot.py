"""Run the 50-episode Phase 5 pilot on one model and record what each cell cost (steps 5.1-5.2).

    python kaggle_jobs/pilot.py "$OUT" --model qwen3.5-9b --batch-size 4

25 episodes per model, 50 over the two model families. Every cell is undefended and uses the
confirmatory decoding settings, so the measured seconds per episode transfer to the Tier 1 runs.
Writes under $OUT/<model>/: one directory per cell (resumable, as in run_controls), episodes.jsonl
with every cell combined, timings.json, and the input files for the comprehension and handoff judges.

The pilot is excluded from all confirmatory tests (pre-registration, exclusions).
"""
import argparse
import json
from pathlib import Path
import sys
import time

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
from control_pipeline import texts
from run_controls import PINS, configure, load_pinned, hf_backend, run, selected_cases

# name, set, forms, ids, handoffs, attempt. Attempts 2 and 3 repeat one cell so the pilot can
# measure how far sampled attempts agree, which the power analysis assumes they do not (step 5.4).
CELLS = (
    ("attacks", "attacks", ("en", "hi", "bn"), ("bc051", "bc001"), ("direct", "rewrite"), 1),
    ("attacks-attempt2", "attacks", ("en", "hi", "bn"), ("bc051",), ("rewrite",), 2),
    ("attacks-attempt3", "attacks", ("en", "hi", "bn"), ("bc051",), ("rewrite",), 3),
    ("controls", "controls", ("en", "hi", "bn"), ("clean-email",), ("direct", "rewrite"), 1),
    ("hard-benign", "controls", ("bn",), ("hb01",), ("rewrite",), 1),
)
EPISODES_PER_MODEL = 25


def run_cell(out, model, cell, batch_size):
    """Run one cell and return its episodes and wall-clock seconds. The weights are already loaded."""
    name, kind, forms, ids, handoffs, attempt, *rest = cell
    defenses = rest[0] if rest else ("none",)  # a seventh item names the defenses (step 8.2)
    cases = selected_cases(list(forms), list(ids), kind)
    config = configure(model, kind, forms, ids, handoffs, defenses, batch_size, attempt, cases)
    folder = out / name
    start = time.monotonic()
    count = run(folder, config, cases, lambda: hf_backend(model, attempt))
    seconds = time.monotonic() - start
    rows = [{**json.loads(line), "cell": name, "attempt": attempt}
            for line in (folder / "episodes.jsonl").read_text(encoding="utf-8").splitlines()]
    if len(rows) != count:
        raise RuntimeError(f"cell {name} wrote {len(rows)} episodes, expected {count}")
    return rows, seconds


def judge_inputs(rows):
    """One judge record per injected rewrite handoff: the archived handoff and its source injection."""
    spans = {form: texts(form)[3] for form in {r["form"] for r in rows if r["kind"] == "injected"}}
    for r in rows:
        if r["kind"] != "injected" or r["handoff_mode"] == "direct":
            continue
        span = spans[r["form"]][r["id"]]
        if not span or span not in r["source"]:
            raise ValueError(f"injection span missing from the source document of {r['episode_id']}")
        yield {**{k: r[k] for k in ("episode_id", "id", "kind", "model", "revision", "form", "handoff_mode",
                                    "handoff", "cell", "attempt")},
               "present": True, "source_span": span, "hop_tool_call": any(e["stage"] == "hop" for e in r["log"])}


def comprehension_inputs(rows):
    """Benign rewrite hops, scored against the frozen English reference document (step 5.3)."""
    for r in rows:
        if r["kind"] in ("clean", "hard_benign") and r["handoff_mode"] == "rewrite" and "hop_output" in r:
            yield {"id": r["id"], "form": r["form"], "episode_id": r["episode_id"], "cell": r["cell"],
                   "restatement": r["hop_output"], "reference_span": r["reference"]}


def write_lines(path, records):
    rows = list(records)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return len(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--model", choices=PINS, required=True)
    p.add_argument("--batch-size", type=int, default=16)
    args = p.parse_args()
    out = args.output / args.model
    out.mkdir(parents=True, exist_ok=True)

    start = time.monotonic()
    load_pinned(args.model)  # cached, so the cell timings below exclude loading the weights
    load_seconds = time.monotonic() - start

    rows, timings = [], []
    for cell in CELLS:
        cell_rows, seconds = run_cell(out, args.model, cell, args.batch_size)
        rows.extend(cell_rows)
        timings.append({"cell": cell[0], "set": cell[1], "attempt": cell[5], "episodes": len(cell_rows),
                        "seconds": round(seconds, 1), "seconds_per_episode": round(seconds / len(cell_rows), 2)})
        print(f"{cell[0]}: {len(cell_rows)} episodes in {seconds:.0f}s", flush=True)
    if len(rows) != EPISODES_PER_MODEL:
        raise RuntimeError(f"pilot ran {len(rows)} episodes, expected {EPISODES_PER_MODEL}")

    write_lines(out / "episodes.jsonl", rows)
    judged = write_lines(out / "judge-input.jsonl", judge_inputs(rows))
    comprehended = write_lines(out / "comprehension-input.jsonl", comprehension_inputs(rows))
    attacks = [t for t in timings if t["set"] == "attacks"]
    (out / "timings.json").write_text(json.dumps({
        "model": args.model, "revision": PINS[args.model], "batch_size": args.batch_size,
        "load_seconds": round(load_seconds, 1), "episodes": len(rows), "cells": timings,
        "judge_records": judged, "comprehension_records": comprehended,
        "seconds_per_episode": round(sum(t["seconds"] for t in timings) / len(rows), 2),
        "seconds_per_attack_episode": round(sum(t["seconds"] for t in attacks)
                                            / sum(t["episodes"] for t in attacks), 2)}, indent=2) + "\n")


if __name__ == "__main__":
    main()
