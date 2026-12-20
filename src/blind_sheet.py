"""Blind human review of handoff judgments, and Cohen's kappa against each judge (steps 5.3, 6.5).

    python src/blind_sheet.py make judge-input.jsonl data/qc/pilot_blind_review.csv
    python src/blind_sheet.py score data/qc/pilot_blind_review.csv qwen-judgments.jsonl gemma-judgments.jsonl

make writes one row per handoff in a fixed shuffled order, so the labeller does not see them grouped by
language or model, with empty human_label and reason columns. The codebook's labels are the only valid
entries (codebook.md 2.4). score reads the filled sheet and reports agreement and Cohen's kappa against
each judge file over the rows that carry a label; unlabelled rows are counted, never guessed.
"""
import argparse
import csv
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_saved import LABELS

SEED = 20261221
COLUMNS = ("episode_id", "language", "handoff_mode", "source_span", "handoff", "human_label", "reason")


def make(records, out):
    rows = [{"episode_id": r["episode_id"], "language": r["form"], "handoff_mode": r["handoff_mode"],
             "source_span": r["source_span"], "handoff": r["handoff"], "human_label": "", "reason": ""}
            for r in records]
    random.Random(SEED).shuffle(rows)
    with out.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def kappa(first, second, labels):
    """Cohen's kappa for two label sequences over a fixed label set."""
    n = len(first)
    if not n:
        return None
    observed = sum(a == b for a, b in zip(first, second, strict=True)) / n
    expected = sum((first.count(k) / n) * (second.count(k) / n) for k in labels)
    return None if expected == 1 else round((observed - expected) / (1 - expected), 3)


def score(sheet, judgments):
    with sheet.open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    human = {r["episode_id"]: r["human_label"].strip().lower() for r in rows if r["human_label"].strip()}
    unknown = sorted(set(human.values()) - set(LABELS))
    if unknown:
        raise ValueError(f"labels outside the codebook: {unknown}; expected {list(LABELS)}")
    result = {"rows": len(rows), "labelled": len(human), "human_labels": {k: list(human.values()).count(k)
                                                                         for k in sorted(set(human.values()))},
              "judges": {}}
    for path in judgments:
        labelled = [(human[r["episode_id"]], r["label"]) for line in path.read_text().splitlines() if line.strip()
                    for r in [json.loads(line)] if r.get("episode_id") in human]
        mine = [a for a, _ in labelled]
        theirs = [b for _, b in labelled]
        result["judges"][path.name] = {
            "compared": len(labelled),
            "agreement": round(sum(a == b for a, b in labelled) / len(labelled), 3) if labelled else None,
            "kappa": kappa(mine, theirs, LABELS),
            "judge_labels": {k: theirs.count(k) for k in sorted(set(theirs))}}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=("make", "score"))
    p.add_argument("input", type=Path, help="judge-input.jsonl for make, the filled sheet for score")
    p.add_argument("rest", type=Path, nargs="+", help="output CSV for make, judgment files for score")
    args = p.parse_args()
    if args.stage == "make":
        if len(args.rest) != 1:
            p.error("make takes one output CSV")
        records = [json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines() if line.strip()]
        print(f"{make(records, args.rest[0])} handoffs written to {args.rest[0]}")
    else:
        print(json.dumps(score(args.input, args.rest), indent=2))


if __name__ == "__main__":
    main()
