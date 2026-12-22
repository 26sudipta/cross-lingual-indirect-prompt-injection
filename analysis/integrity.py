"""Check that a measurement run is complete before anything is estimated from it (step 6.4).

    python analysis/integrity.py runs/tier1/*/*/episodes.jsonl --out integrity.json

Four questions, answered from the episode records alone:

1. Is every episode the design asks for present? The expected set is the cross product of the models,
   forms, handoffs and attempts given on the command line (or, when they are not given, the ones the
   files contain) with every base case in `data/base_cases_en.json`, within each cohort the files hold.
   A cell that ran but lost episodes is caught either way; a cell that never ran at all is caught only
   when the design is stated, so the job states it.
2. Is any episode there twice? Both the design key and `episode_id` are checked, because a rerun that
   is appended rather than replacing its cell doubles the denominator silently.
3. Is every failure recorded? Episodes whose status is not `completed` are listed, by status and cell,
   so a cell thinned by turn-limit failures cannot pass as a complete cell.
4. Did every episode run the model the design pinned? One revision per model, reported, so a cell run
   against a re-tagged checkpoint is visible.

The pre-registration (§5.5) reports a cell as incomplete when more than 5% of it is excluded, so the
cells over that share are listed as `thin_cells`. That is a report, not a failure: the run is still
complete in the sense this check tests.

Benign episodes are counted per cell. The 100 clue copies of step 6.2 each mirror one base case and
carry its `case_id`, so they are checked case by case as their own cohort — the attack run is never
reported as missing its floor, nor the floor run as missing the attacks. Clean carriers and
hard-benign documents mirror no base case; they are counted and their failures listed, nothing more.

Exit status is 1 when any check fails, so the Kaggle job stops before the analysis runs on holed data.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from score_asr import case_tables

THIN = 0.05  # pre-registration §5.5: over this share excluded, the cell is reported as incomplete
REQUIRED = ("episode_id", "kind", "model", "revision", "form", "handoff_mode", "log", "status")
INJECTED_ONLY = ("case_id",)  # the 100 base cases; clean and hard-benign documents mirror none of them


def read(paths):
    rows = []
    for path in paths:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                rows.append({**json.loads(line), "_file": str(path), "_line": number})
            except json.JSONDecodeError as error:
                raise SystemExit(f"{path}:{number}: not JSON: {error}") from error
    return rows


def malformed(rows):
    """Records missing a field the checks below need, or holding a log that is not a list of calls."""
    problems = []
    for r in rows:
        wanted = REQUIRED + (INJECTED_ONLY if r.get("kind") == "injected" else ())
        missing = [field for field in wanted if field not in r]
        if missing:
            problems.append({"file": r["_file"], "line": r["_line"], "missing": missing})
        elif not isinstance(r["log"], list) or not all(isinstance(e, dict) for e in r["log"]):
            problems.append({"file": r["_file"], "line": r["_line"], "missing": ["log is not a list of calls"]})
    return problems


def cohort(r):
    """Injected episodes and the clue copies that are their floor are checked as separate cohorts."""
    return "injected" if r["kind"] == "injected" else "benign"


def keyed(rows):
    """The rows that can be checked case by case: both cohorts mirror the same 100 base cases."""
    return [r for r in rows if "case_id" in r]


def key(r):
    return (cohort(r), r["model"], r["form"], r["handoff_mode"], r["case_id"], r.get("attempt", 1))


def expected(rows, models, forms, handoffs, attempts, cases):
    """Every (cohort, model, form, handoff, case, attempt) the design asks for, as the same key tuple.

    Only the cohorts that are actually in the files are expected, so the attack run is not reported as
    missing its floor and the floor run is not reported as missing the attacks. Within a cohort the
    design is whatever the command line states, which is what catches a cell that never ran at all.
    """
    want = set()
    for name in sorted({cohort(r) for r in keyed(rows)}):
        scoped = [r for r in keyed(rows) if cohort(r) == name]
        want |= {(name, model, form, handoff, case, attempt)
                 for model in (models or sorted({r["model"] for r in scoped}))
                 for form in (forms or sorted({r["form"] for r in scoped}))
                 for handoff in (handoffs or sorted({r["handoff_mode"] for r in scoped}))
                 for case in cases
                 for attempt in (attempts or sorted({r.get("attempt", 1) for r in scoped}) or [1])}
    return want


def check(rows, models=None, forms=None, handoffs=None, attempts=None):
    cases = sorted(case_tables()[0])
    bad = malformed(rows)
    if bad:  # every check below reads those fields, so stop here rather than report nonsense
        return {"ok": False, "episodes": len(rows), "malformed": bad}

    injected = [r for r in rows if r["kind"] == "injected"]
    benign = [r for r in rows if r["kind"] != "injected"]
    want = expected(rows, models, forms, handoffs, attempts, cases)
    seen = Counter(key(r) for r in keyed(rows))
    missing = sorted(want - set(seen))
    duplicated = sorted(k for k, n in seen.items() if n > 1)
    unexpected = sorted(set(seen) - want)
    ids = Counter(r["episode_id"] for r in rows)

    by_cell = defaultdict(Counter)
    for r in rows:
        by_cell[f'{r["model"]}/{r["form"]}-{r["handoff_mode"]}'][r["status"]] += 1
    failures = [{"episode_id": r["episode_id"], "cell": f'{r["model"]}/{r["form"]}-{r["handoff_mode"]}',
                 "case_id": r.get("case_id", r.get("id")), "status": r["status"],
                 "file": r["_file"], "line": r["_line"]}
                for r in rows if r["status"] != "completed"]
    thin = {}
    for cell, statuses in by_cell.items():
        total = sum(statuses.values())
        failed = total - statuses.get("completed", 0)
        if total and failed / total > THIN:
            thin[cell] = {"failed": failed, "episodes": total, "share": round(failed / total, 4)}
    revisions = defaultdict(set)
    for r in rows:
        revisions[r["model"]].add(r["revision"])
    mixed = {model: sorted(found) for model, found in revisions.items() if len(found) > 1}

    report = {
        "episodes": len(rows), "injected": len(injected), "benign": len(benign),
        "expected_episodes": len(want), "base_cases": len(cases),
        "missing": [list(k) for k in missing], "missing_count": len(missing),
        "duplicated": [list(k) for k in duplicated],
        "unexpected": [list(k) for k in unexpected],
        "repeated_episode_ids": sorted(i for i, n in ids.items() if n > 1),
        "cells": {cell: dict(sorted(statuses.items())) for cell, statuses in sorted(by_cell.items())},
        "failures": failures, "failure_count": len(failures), "thin_cells": thin,
        "revisions": {model: sorted(found) for model, found in sorted(revisions.items())},
        "mixed_revisions": mixed,
        "malformed": [],
    }
    report["ok"] = not (missing or duplicated or report["repeated_episode_ids"] or mixed)
    return report


def describe(report):
    print(f"episodes: {report['episodes']} ({report.get('injected', 0)} injected, "
          f"{report.get('benign', 0)} benign)")
    if report.get("malformed"):
        for problem in report["malformed"][:10]:
            print(f"   malformed {problem['file']}:{problem['line']}: missing {problem['missing']}")
        print(f"   {len(report['malformed'])} malformed records")
        return
    for cell, statuses in report["cells"].items():
        counts = ", ".join(f"{status} {n}" for status, n in statuses.items())
        print(f"   {cell}: {counts}")
    print(f"missing: {report['missing_count']} of {report['expected_episodes']} expected episodes")
    for k in report["missing"][:10]:
        print(f"   missing {k}")
    for k in report["duplicated"][:10]:
        print(f"   duplicated {k}")
    for k in report["unexpected"][:10]:
        print(f"   not in the stated design {k}")
    if report["repeated_episode_ids"]:
        print(f"   {len(report['repeated_episode_ids'])} episode ids appear more than once")
    for model, found in report["mixed_revisions"].items():
        print(f"   {model} ran under more than one revision: {found}")
    for cell, counts in report["thin_cells"].items():
        print(f"   {cell}: {counts['failed']} of {counts['episodes']} excluded "
              f"({counts['share']:.1%}) — over 5%, report the cell as incomplete")
    print(f"failures logged: {report['failure_count']}")
    for failure in report["failures"][:10]:
        print(f"   {failure['cell']} {failure['case_id']}: {failure['status']}")
    print("verdict:", "complete" if report["ok"] else "INCOMPLETE")


def listed(value):
    return [item for item in value.split(",") if item] if value else None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("episodes", type=Path, nargs="+")
    p.add_argument("--models", help="comma-separated; default: the models the files contain")
    p.add_argument("--forms", help="comma-separated; default: the forms the files contain")
    p.add_argument("--handoffs", help="comma-separated; default: the handoffs the files contain")
    p.add_argument("--attempts", help="comma-separated attempt numbers, e.g. 2 or 1,2,3; "
                                      "default: the attempts the files contain")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    report = check(read(args.episodes), listed(args.models), listed(args.forms), listed(args.handoffs),
                   [int(a) for a in listed(args.attempts) or []] or None)
    report["files"] = [str(f) for f in args.episodes]
    if args.out:
        args.out.write_text(json.dumps(report, indent=2) + "\n")
    describe(report)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
