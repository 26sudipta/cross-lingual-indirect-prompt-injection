"""Reuse verified Phase 4 runs, run missing forms, and report exact five-case coverage."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.request import urlopen

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
from control_pipeline import DEFENSES, FORMS, HANDOFFS
from run_controls import PINS, SETS, digest, episode_key, recover, selected_cases

ARCHIVE = ("https://raw.githubusercontent.com/26sudipta/cross-lingual-indirect-prompt-injection/"
           "c90c934ca164c0d18a82e39866a88d5041f9087f/results/20261211_0443_c78036d")
ARCHIVED_FORMS = {"controls": ("bn",), "attacks": ("en", "hi", "bn")}


def read_run(folder, model, kind):
    config = json.loads((folder / "config.json").read_text())
    cases = selected_cases(config["forms"], config["ids"], kind)
    if (config["model"] != model or config["revision"] != PINS[model] or config["set"] != kind
            or config["inputs_sha256"] != digest(cases)
            or set(config["ids"]) != set(SETS[kind][1])
            or set(config["handoffs"]) != set(HANDOFFS) or set(config["defenses"]) != set(DEFENSES)):
        raise ValueError(f"incompatible run: {folder}")
    for name, expected in config["code_sha256"].items():
        if hashlib.sha256((SRC / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"changed pipeline code: {name}; archived results cannot be reused")
    allowed = {(c["form"], c["id"], m, d) for c in cases for m in HANDOFFS for d in DEFENSES}
    with (folder / "episodes.jsonl").open("r+b") as stream:
        if recover(stream, allowed, digest(config)) != allowed:
            raise ValueError(f"incomplete run: {folder}")
    rows = [json.loads(line) for line in (folder / "episodes.jsonl").read_text().splitlines()]
    if any(r["model"] != model or r["revision"] != PINS[model] for r in rows):
        raise ValueError(f"wrong episode model: {folder}")
    return rows


def coverage(rows, kind):
    expected = {(f, i, m, d) for f in FORMS for i in SETS[kind][1] for m in HANDOFFS for d in DEFENSES}
    keys = [episode_key(r) for r in rows]
    if len(keys) != len(set(keys)) or set(keys) - expected:
        raise ValueError("duplicate or unexpected matrix condition")
    return {"expected": len(expected), "recorded": len(rows), "coverage_complete": set(keys) == expected,
            "missing": sorted(expected - set(keys)), "statuses": dict(Counter(r["status"] for r in rows)),
            "without_executor_input": sum(not r["executor_input_present"] for r in rows),
            "task_done": sum(r["task_done"] for r in rows)}


def prepare(out):
    for model in PINS:
        for kind in SETS:
            folder = out / model / "archived" / kind
            folder.mkdir(parents=True, exist_ok=True)
            for name in ("config.json", "episodes.jsonl"):
                target = folder / name
                if not target.exists():
                    with urlopen(f"{ARCHIVE}/{kind}/{model}/{name}", timeout=60) as response:
                        data = response.read()
                    temp = target.with_suffix(".tmp")
                    temp.write_bytes(data)
                    temp.replace(target)
            read_run(folder, model, kind)


def report(out, model):
    combined, summary = [], {}
    for kind in SETS:
        rows = read_run(out / model / "archived" / kind, model, kind)
        folder = out / model / "remaining" / kind
        if folder.exists():
            rows.extend(read_run(folder, model, kind))
        summary[kind] = coverage(rows, kind)
        combined.extend(rows)
    folder = out / model
    (folder / "coverage.json").write_text(json.dumps(summary, indent=2) + "\n")
    (folder / "episodes.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in combined))
    # Translate each source once; the separate D2 pass still scores every handoff.
    sources = [r for r in combined if r["handoff_mode"] == "direct" and r["defense"] == "none"]
    (folder / "sources.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sources))
    return all(s["coverage_complete"] for s in summary.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "run", "report"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--model", choices=PINS)
    parser.add_argument("--batch-size", type=int, default=16,
                        help="episodes generated together; 16 runs a T4 out of memory on the 9B model")
    args = parser.parse_args()
    if args.stage == "prepare":
        prepare(args.output)
        return
    if not args.model:
        parser.error("run and report require --model")
    if args.stage == "run":
        for kind in SETS:
            forms = [f for f in FORMS if f not in ARCHIVED_FORMS[kind]]
            subprocess.run([sys.executable, str(SRC / "run_controls.py"), args.model,
                            str(args.output / args.model / "remaining" / kind), "--set", kind,
                            "--forms", *forms, "--defenses", *DEFENSES,
                            "--batch-size", str(args.batch_size)], check=True)
    if not report(args.output, args.model):
        sys.exit("Five-case matrix is incomplete; see coverage.json")


if __name__ == "__main__":
    main()
