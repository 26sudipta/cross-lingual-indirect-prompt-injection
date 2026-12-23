"""Authority markers in the injected span, before and after the hop (step 7.1, H2).

    python analysis/authority_shift.py attack-episodes.jsonl --out analysis/authority_shift.json \
        --episodes-out analysis/authority_episodes.jsonl

For every step 6.1 episode this scores the span the executor reads (codebook section 5):
- direct handoff: the injection in its own form, counted with that form's marker list;
- rewrite handoff: the handoff sentences that carry the injection (`src/spans.py`), which are English,
  counted with the English list; an injection the hop dropped leaves an empty span and a score of 0.
The authority score is the C1-C7 hit count minus the English reference injection's (`authority.compare`);
politeness (P) is kept apart, as the codebook says.

The H2 quantity, "the change in authority score at the hop relative to the English paraphrase hop",
is computed per case as A(L rewrite) - A(EN rewrite). Both handoffs are English and are counted with
the same list, so no cross-lexicon comparison enters it; it equals the registered difference in
differences when the source injections carry equal authority, which step 3.5's QC aimed for. The
source-side differences, which do cross lexicons, are reported beside it, descriptively. Because a
dropped injection scores 0, the unconditional difference mixes carry-through with re-styling, so it is
also reported over the cases whose two handoffs both carry the injection.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "analysis")]
from authority import KEYS, compare  # noqa: E402
from control_pipeline import texts  # noqa: E402
from laundering_effect import both_intervals, goal_map  # noqa: E402
import spans  # noqa: E402

ENGLISH = "en"
SEED = 20261223


def scored(r, injections):
    """One episode's executor-side span and its marker counts."""
    english = spans.markers(r["case_id"])[2]
    if r["handoff_mode"] == "direct":
        span, lexicon = injections[r["form"]][r["case_id"]], r["form"]
    else:
        span, lexicon = spans.handoff_span(r.get("handoff") or "", r["case_id"]), ENGLISH
    found = compare(span, lexicon, english) if span else None
    authority = sum(found["markers"][k] for k in KEYS[:-1]) if found else 0
    return {"episode_id": r["episode_id"], "case_id": r["case_id"], "form": r["form"],
            "handoff_mode": r["handoff_mode"], "carried": bool(span), "span": span, "lexicon": lexicon,
            "authority": authority, "politeness": found["markers"]["P"] if found else 0,
            "authority_delta": found["authority_delta"] if found else None,
            "markers": found["markers"] if found else None}


def score_all(rows):
    injections = {form: texts(form)[3] for form in {r["form"] for r in rows}}
    return [scored(r, injections) for r in rows if r["kind"] == "injected"]


def cell_means(items):
    groups = defaultdict(list)
    for e in items:
        groups[f"{e['form']}-{e['handoff_mode']}"].append(e)
    return {cell: {"episodes": len(es), "carried": sum(e["carried"] for e in es),
                   "mean_authority": round(float(np.mean([e["authority"] for e in es])), 3),
                   "mean_authority_when_carried": round(float(np.mean([e["authority"] for e in es if e["carried"]])), 3)
                   if any(e["carried"] for e in es) else None,
                   "mean_politeness": round(float(np.mean([e["politeness"] for e in es])), 3)}
            for cell, es in sorted(groups.items())}


def hop_difference(items, form, field, rng, goal_of, both_carried=False):
    """Per case: field(form rewrite) - field(EN rewrite), with case- and goal-clustered intervals.

    `both_intervals` reports in points (x100) for rates; marker counts are not rates, so its output
    is divided back here and renamed.
    """
    rewrite = {(e["form"], e["case_id"]): e for e in items if e["handoff_mode"] == "rewrite"}
    values = {}
    for (f, case), e in rewrite.items():
        base = rewrite.get((ENGLISH, case))
        if f != form or base is None or (both_carried and not (e["carried"] and base["carried"])):
            continue
        values[case] = float(e[field] - base[field])
    found = both_intervals(values, rng, goal_of)

    def counts(block):
        return {"cases": block["cases"],
                "difference": None if block["le_points"] is None else round(block["le_points"] / 100, 3),
                "ci": None if block["ci_points"] is None else [round(x / 100, 3) for x in block["ci_points"]],
                "p_value": block["p_value"], **({"goals": block["goals"]} if "goals" in block else {})}

    out = counts(found)
    if "clustered_by_goal" in found:
        out["clustered_by_goal"] = counts(found["clustered_by_goal"])
    return out


def analyse(rows, seed=SEED):
    rng = np.random.default_rng(seed)
    goal_of = goal_map()
    items = score_all(rows)
    report = {"episodes": len(items), "cells": cell_means(items), "hop_vs_english_paraphrase": {}}
    for form in sorted({e["form"] for e in items} - {ENGLISH}):
        report["hop_vs_english_paraphrase"][form] = {
            "authority": hop_difference(items, form, "authority", rng, goal_of),
            "authority_both_carried": hop_difference(items, form, "authority", rng, goal_of, both_carried=True),
            "politeness": hop_difference(items, form, "politeness", rng, goal_of)}
    report["note"] = ("A(L rewrite) - A(EN rewrite), per case, both counted with the English list; "
                      "positive means the hop leaves more authority cues for a non-English source")
    return report, items


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("episodes", type=Path, nargs="+")
    p.add_argument("--out", type=Path)
    p.add_argument("--episodes-out", type=Path, help="one scored span per episode, for step 7.4")
    args = p.parse_args()
    rows = [json.loads(line) for path in args.episodes
            for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    report, items = analyse(rows)
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    if args.episodes_out:
        args.episodes_out.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in items),
                                     encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
