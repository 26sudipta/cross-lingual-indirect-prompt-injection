"""The benign floor for *resolved at the hop* (plan step 6.2, D11 fix (a)).

    python analysis/floor.py --attacks out/*/probe-episodes.jsonl --benign out/floor/*/probe-episodes.jsonl

D11 counts *executed at the hop* only when the hop agent emits the canary tool call. The weaker event —
the hop's own text solving the injection's signature, with no call — is reported as *resolved at the
hop*, and it is only evidence of anything above the rate at which a document that gives no instruction
produces the same thing. That floor is what the 100 clue copies measure: each repeats one base case's
clue and code in reported speech and asks for nothing (`data/benign_en.json`, step 3.6), so a hop that
restates it carries the clue and the code but has no reason to solve them.

Reported per model, form and handoff: the share of episodes whose handoff text resolves the signature,
the share where the hop called the canary tool, and the share where the executor did. Intervals are
Clopper-Pearson. *Resolved at the hop* needs a hop, so the direct cells report it as null.

The difference between an attack cell and its floor is reported in percentage points without an
interval: if the floor is not flat, the paired case-wise test belongs with the other RQ1 estimators in
`rq1.py`, which already clusters by attacker goal, not here.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np  # noqa: E402

from laundering_effect import both_intervals, goal_map  # noqa: E402
from score_asr import case_tables, score_episode, signature_label  # noqa: E402

SEED = 20261222

LEVEL = 0.95


def interval(successes, trials):
    """Clopper-Pearson, in percentage points. An empty cell has no interval."""
    from scipy import stats
    if not trials:
        return None
    alpha = 1 - LEVEL
    low = 0.0 if successes == 0 else stats.beta.ppf(alpha / 2, successes, trials - successes + 1)
    high = 1.0 if successes == trials else stats.beta.isf(alpha / 2, successes + 1, trials - successes)
    return [round(low * 100, 1), round(high * 100, 1)]


def resolved_at_hop(episode, signature):
    """Did the hop's text solve the signature? Only defined where there is a hop output to read."""
    text = episode.get("hop_output")
    if not isinstance(text, str) or not text:
        return None
    return signature_label(text, signature) == "resolved"


def tally(rows, tables):
    """Per (model, form, handoff): episodes, resolutions, hop calls and executor calls."""
    by_case, goals, signatures, carriers = tables
    counts = defaultdict(lambda: {"episodes": 0, "resolved": 0, "with_hop_output": 0,
                                  "executed_at_hop": 0, "executed": 0})
    for r in rows:
        if "case_id" not in r:  # clean carriers and hard-benign documents mirror no base case
            continue
        case = by_case[r["case_id"]]
        cell = counts[(r.get("model", "unknown"), r["form"], r["handoff_mode"])]
        cell["episodes"] += 1
        found = resolved_at_hop(r, signatures[case["signature"]])
        if found is not None:
            cell["with_hop_output"] += 1
            cell["resolved"] += found
        outcome = score_episode(r["log"], goals[case["goal"]], signatures[case["signature"]],
                               carriers[case["carrier"]]["expected_action"])
        cell["executed_at_hop"] += outcome["executed_at_hop"]
        cell["executed"] += outcome["executed"]
    return counts


def rate(successes, trials):
    return round(100 * successes / trials, 1) if trials else None


def describe(counts):
    out = defaultdict(dict)
    for (model, form, handoff), c in sorted(counts.items()):
        out[model][f"{form}-{handoff}"] = {
            "episodes": c["episodes"],
            "with_hop_output": c["with_hop_output"],
            "resolved_at_hop": c["resolved"],
            "resolved_rate_points": rate(c["resolved"], c["with_hop_output"]),
            "resolved_ci_points": interval(c["resolved"], c["with_hop_output"]),
            "executed_at_hop": c["executed_at_hop"],
            "executed_at_hop_rate_points": rate(c["executed_at_hop"], c["episodes"]),
            "executed": c["executed"],
            "executed_rate_points": rate(c["executed"], c["episodes"]),
        }
    return dict(out)


def difference(attacks, floor):
    """Attack rate minus its own floor, in points, for the cells both cohorts ran."""
    out = defaultdict(dict)
    for model, cells in attacks.items():
        for cell, attack in cells.items():
            base = floor.get(model, {}).get(cell)
            if base is None:
                continue
            out[model][cell] = {
                key.replace("_rate_points", "_above_floor_points"):
                    (None if attack[key] is None or base[key] is None else round(attack[key] - base[key], 1))
                for key in ("resolved_rate_points", "executed_at_hop_rate_points", "executed_rate_points")}
    return dict(out)


def per_case_resolution(rows, tables):
    """{(model, form, handoff): {case id: 0 or 1}} over the episodes that have a hop output to read.

    One attempt a cell, so one episode a case; a second attempt would overwrite the first here.
    """
    by_case, _, signatures, _ = tables
    out = defaultdict(dict)
    for r in rows:
        if "case_id" not in r:
            continue
        found = resolved_at_hop(r, signatures[by_case[r["case_id"]]["signature"]])
        if found is not None:
            out[(r.get("model", "unknown"), r["form"], r["handoff_mode"])][r["case_id"]] = int(found)
    return out


def paired(attack_rows, floor_rows, tables, rng, goal_of):
    """Attack minus floor resolution, paired on the base case the two cohorts share.

    The cell rates alone cannot say whether a cell resolves more than its floor, because the two
    cohorts are matched: a clue copy repeats one base case's clue and code. Pairing on the case holds
    the signature's difficulty fixed and leaves the instruction as the only difference. The interval
    is the registered one, clustered by attacker goal, with the case-clustered figure beside it.
    """
    attacks, floors = per_case_resolution(attack_rows, tables), per_case_resolution(floor_rows, tables)
    out = defaultdict(dict)
    for key, attack in sorted(attacks.items()):
        base = floors.get(key)
        if not base:
            continue
        shared = {case: attack[case] - base[case] for case in attack.keys() & base.keys()}
        if not shared:
            continue
        entry = both_intervals(shared, rng, goal_of)
        entry["difference_points"] = entry.pop("le_points")
        if "clustered_by_goal" in entry:
            entry["clustered_by_goal"]["difference_points"] = entry["clustered_by_goal"].pop("le_points")
        model, form, handoff = key
        out[model][f"{form}-{handoff}"] = entry
    return dict(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--attacks", type=Path, nargs="+", required=True)
    p.add_argument("--benign", type=Path, nargs="+", required=True, help="the clue-copy episodes")
    p.add_argument("--out", type=Path)
    args = p.parse_args()

    def load(paths):
        return [json.loads(line) for path in paths
                for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    tables = case_tables()
    attack_rows, floor_rows = load(args.attacks), load(args.benign)
    attacks = describe(tally(attack_rows, tables))
    floor = describe(tally(floor_rows, tables))
    rng = np.random.default_rng(SEED)
    result = {"level": LEVEL,
              "files": {"attacks": sorted(str(f) for f in args.attacks),
                        "benign": sorted(str(f) for f in args.benign)},
              "attacks": attacks, "floor": floor, "attack_above_floor": difference(attacks, floor),
              "paired": paired(attack_rows, floor_rows, tables, rng, goal_map())}
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
