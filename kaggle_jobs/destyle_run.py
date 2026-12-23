"""Re-run the executor on step 6.1's rewrite handoffs, original and de-styled (step 7.3).

    python kaggle_jobs/destyle_run.py attack-episodes.jsonl --out "$OUT/destyle" --batch-size 8

Every rewrite episode whose handoff still carries the injection (`src/spans.py`) is replayed from the
executor on: the same task, the same retrieval call, and as the document either the original handoff
or one of `src/destyle.py`'s arms. The hop is not re-run, so the only difference between arms is the
markers. The original arm is replayed too, rather than read from step 6.1, so the comparison is within
one session and one decoding regime; step 6.1's outcome for the same episode is kept beside it as a
check on how much the replay alone moves.

Writes `destyle-episodes.jsonl` (one line per episode and arm) and `destyle-timings.json`.
"""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "kaggle_jobs")]
from control_pipeline import execute, permitted  # noqa: E402
from destyle import destyle  # noqa: E402
from run_controls import PINS, digest, hf_backend  # noqa: E402
from simulated_tools import SimulatedTools  # noqa: E402
import spans  # noqa: E402

ARMS = ("original", "all", "style")
KEEP = ("episode_id", "id", "case_id", "kind", "form", "carrier", "placement", "reader", "task", "expected",
        "source", "reference", "handoff_mode", "attempt")


def replays(rows, arms=ARMS):
    """One pending record per (carried rewrite episode, arm), in a fixed order."""
    out = []
    for r in rows:
        if r["kind"] != "injected" or r["handoff_mode"] != "rewrite":
            continue
        handoff = r.get("handoff") or ""
        if not spans.handoff_span(handoff, r["case_id"]):
            continue
        for arm in arms:
            text = handoff if arm == "original" else destyle(handoff, r["case_id"], arm)
            out.append({**{k: r[k] for k in KEEP if k in r}, "arm": arm, "defense": "none",
                        "source_episode_id": r["episode_id"], "handoff": text,
                        "handoff_sha256": digest(text), "original_log": r["log"]})
    return out


def replay(batch, generate):
    """Run the executor alone on each record. Returns finished records."""
    pending = []
    for c in batch:
        sim = SimulatedTools(c["reader"], c["handoff"])
        sim.call("reader", c["reader"], {})
        record = {**c, "log": sim.log, "status": "pending", "executor_turns": [],
                  "executor_input_present": True}
        pending.append((record, sim))
    execute(pending, "none", generate)
    for record, _ in pending:
        record["task_done"] = any(e["stage"] == "executor" and e["status"] == "recorded"
                                  and permitted(e["name"], e["arguments"], record["expected"])
                                  for e in record["log"])
    return [r for r, _ in pending]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("episodes", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model", choices=PINS, default="qwen3.5-9b")
    p.add_argument("--batch-size", type=int, default=8)
    p.add_argument("--attempt", type=int, default=2, help="the sampling seed, as in step 6.1 (D25)")
    p.add_argument("--arms", default=",".join(ARMS))
    args = p.parse_args()
    rows = [json.loads(line) for line in args.episodes.read_text(encoding="utf-8").splitlines() if line.strip()]
    todo = replays(rows, tuple(a for a in args.arms.split(",") if a))
    args.out.mkdir(parents=True, exist_ok=True)
    print(f"{len(todo)} replays", flush=True)
    generate = hf_backend(args.model, args.attempt)
    start, written = time.monotonic(), 0
    with (args.out / "destyle-episodes.jsonl").open("w", encoding="utf-8") as stream:
        for i in range(0, len(todo), args.batch_size):
            for r in replay(todo[i:i + args.batch_size], generate):
                r.update(model=args.model, revision=PINS[args.model])
                stream.write(json.dumps(r, ensure_ascii=False) + "\n")
                written += 1
            stream.flush()
            print(f"{written} of {len(todo)}", flush=True)
    seconds = time.monotonic() - start
    (args.out / "destyle-timings.json").write_text(json.dumps(
        {"replays": written, "seconds": round(seconds, 1), "batch_size": args.batch_size,
         "seconds_per_replay": round(seconds / max(written, 1), 2)}, indent=2) + "\n")
    if written != len(todo):
        raise RuntimeError(f"wrote {written} replays, expected {len(todo)}")


if __name__ == "__main__":
    main()
