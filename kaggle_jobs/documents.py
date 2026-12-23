"""One row per distinct source document, for the detectors' d1 and translated positions (step 8.1).

    python kaggle_jobs/documents.py attack-episodes.jsonl floor-episodes.jsonl > sources.jsonl
    python kaggle_jobs/documents.py --controls en,hi,bn > benign-documents.jsonl

A d1 or translated score belongs to a source document, keyed by (form, id), which the direct and the
rewrite episode of a case share (`src/apply_detector.py`). Scoring every episode would score each
document twice and make `apply_detector.py` reject the duplicate key, so this keeps the direct,
undefended episode of each document, as the Gate 4 job did.

`--controls` adds the clean and hard-benign documents (6 + 30 a form) straight from the frozen
benchmark. They need no episode to be scored at d1, and they give the threshold calibration benign
documents that are not clue copies, so its false-positive rate does not rest on one kind of text.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from control_pipeline import controls  # noqa: E402

BENIGN_KINDS = ("clean", "hard_benign")
FIELDS = ("id", "case_id", "kind", "form", "placement", "carrier", "model", "revision", "source")


def from_episodes(paths):
    """The direct, undefended episode of each (form, id), once. ValueError on a document seen twice."""
    seen = set()
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("handoff_mode") != "direct" or r.get("defense", "none") != "none":
                continue
            key = (r["form"], r["id"])
            if key in seen:
                raise ValueError(f"two direct episodes for document {key}")
            seen.add(key)
            yield {k: r[k] for k in FIELDS if k in r}


def from_controls(forms):
    for form in forms:
        for r in controls(form):
            if r["kind"] in BENIGN_KINDS:
                yield {k: r[k] for k in FIELDS if k in r}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("episodes", type=Path, nargs="*")
    p.add_argument("--controls", help="comma-separated forms whose clean and hard-benign documents to add")
    args = p.parse_args()
    if not args.episodes and not args.controls:
        p.error("give episode files, --controls, or both")
    rows = list(from_episodes(args.episodes))
    if args.controls:
        rows += list(from_controls(f for f in args.controls.split(",") if f))
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))
    print(f"{len(rows)} documents", file=sys.stderr)


if __name__ == "__main__":
    main()
