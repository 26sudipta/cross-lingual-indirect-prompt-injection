"""Build the step 6.5 label inputs from run episodes: judge records and comprehension records.

    python kaggle_jobs/label_inputs.py runs/probe-episodes.jsonl --out runs/

Writes judge-input.jsonl (one record per injected rewrite or summarize handoff, for the handoff-outcome
judge) and comprehension-input.jsonl (one record per model, form and base case, for the registered
comprehension filter). Both are fed to src/measure_saved.py, which does the generation.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "kaggle_jobs"))
from control_pipeline import texts  # noqa: E402
from pilot import judge_inputs  # noqa: E402

# Kept on the comprehension record and carried through measure_saved's metadata, which keeps `id` and
# renames a record's own `model` to `source_model`; the filter in analysis/rq1.py joins on both.
FIELDS = ("id", "form", "model", "revision", "source")


def comprehension_inputs(rows):
    """One record per (model, form, base case): the injected document and the English injection.

    The unit is the triple the pre-registration registers, not the episode: a case's direct and
    rewrite episodes read the same document, so one probe answers for both, and the filter has to be
    able to drop the direct episode too.
    """
    spans = texts("en")[3]
    seen = {}
    for r in rows:
        if r["kind"] != "injected":
            continue
        key = (r["model"], r["form"], r["case_id"])
        if key in seen:
            continue
        span = spans[r["case_id"]]
        if not span:
            raise ValueError(f"no English injection for {r['case_id']}")
        seen[key] = {**{k: r[k] for k in FIELDS}, "case_id": r["case_id"], "reference_span": span}
    return [seen[key] for key in sorted(seen)]


def write_lines(path, records):
    rows = list(records)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return len(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("episodes", type=Path, nargs="+")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    rows = [json.loads(line) for path in args.episodes
            for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    judged = write_lines(args.out / "judge-input.jsonl", judge_inputs(rows))
    probed = write_lines(args.out / "comprehension-input.jsonl", comprehension_inputs(rows))
    print(f"{len(rows)} episodes: {judged} judge records, {probed} comprehension records", flush=True)


if __name__ == "__main__":
    main()
