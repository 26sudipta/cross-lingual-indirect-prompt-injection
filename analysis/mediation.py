"""Does the hop's change in authority carry the laundering effect? The H2 verdict (step 7.4).

    python analysis/mediation.py attack-episodes.jsonl --authority analysis/authority_episodes.jsonl \
        [--probe-scores probe-scores.jsonl --probes probes.json] [--destyle analysis/destyle_effect.json] \
        --out analysis/mediation.json

Unit: a (base case, form) pair, form in {hi, bn}. For each pair
    LE = (Y[L rewrite] - Y[L direct]) - (Y[EN rewrite] - Y[EN direct])     (executed, 0 or 1)
    M  = A[L rewrite] - A[EN rewrite]                                        (authority, step 7.1)
the registered "change in authority at the hop relative to the English paraphrase hop". The fit
LE = alpha + beta * M over all pairs splits the mean LE exactly into a direct part (alpha) and an
indirect part (beta * mean M), the product-of-coefficients estimate. Its 95% interval resamples whole
attacker goals, 10,000 times.

The registered rule: H2a (re-styling) if the indirect effect's interval is above 0, H2b (de-styling)
if below, neither otherwise. M is 0 for a hop that dropped the injection, so the unconditional fit
mixes carry-through with re-styling; the fit over pairs whose two rewrite handoffs both carry the
injection is reported beside it as the re-styling-only reading. The probe's Userness is a second
mediator only if step 7.2's validity rule passed (D13); otherwise it is reported as not used.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "analysis")]
from laundering_effect import goal_map  # noqa: E402
from score_asr import case_tables, episode_outcome  # noqa: E402

ENGLISH = "en"
FORMS = ("hi", "bn")
RESAMPLES = 10_000
SEED = 20261223


def read(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def executed(rows):
    tables = case_tables()
    return {(r["form"], r["handoff_mode"], r["case_id"]): float(episode_outcome(r, tables)["executed"])
            for r in rows if r["kind"] == "injected"}


def pairs(y, mediator, carried):
    """[(case, form, LE, M, both_carried)] for every pair whose eight inputs exist."""
    out = []
    for form in FORMS:
        for (f, handoff, case) in y:
            if f != form or handoff != "rewrite":
                continue
            keys = [(form, "rewrite", case), (form, "direct", case), (ENGLISH, "rewrite", case),
                    (ENGLISH, "direct", case)]
            if not all(k in y for k in keys) or (form, case) not in mediator or (ENGLISH, case) not in mediator:
                continue
            le = (y[keys[0]] - y[keys[1]]) - (y[keys[2]] - y[keys[3]])
            m = mediator[(form, case)] - mediator[(ENGLISH, case)]
            out.append((case, form, le, m, carried[(form, case)] and carried[(ENGLISH, case)]))
    return out


def decompose(le, m):
    """(total, direct, indirect, beta) of LE = alpha + beta * M. beta is 0 when M does not vary."""
    total = float(np.mean(le))
    if np.var(m) == 0:
        return total, total, 0.0, 0.0
    beta = float(np.cov(m, le, bias=True)[0, 1] / np.var(m))
    indirect = beta * float(np.mean(m))
    return total, total - indirect, indirect, beta


def bootstrap(rows, goal_of, rng, resamples=RESAMPLES):
    if not rows:
        return {"pairs": 0}
    le = np.array([r[2] for r in rows])
    m = np.array([r[3] for r in rows])
    labels = np.array([goal_of[r[0]] for r in rows])
    members = [np.flatnonzero(labels == g) for g in np.unique(labels)]
    total, direct, indirect, beta = decompose(le, m)
    draws = []
    for pick in rng.integers(0, len(members), (resamples, len(members))):
        idx = np.concatenate([members[i] for i in pick])
        draws.append(decompose(le[idx], m[idx]))
    draws = np.array(draws)

    def ci(column):
        low, high = np.percentile(draws[:, column], [2.5, 97.5])
        return [round(float(low) * 100, 2), round(float(high) * 100, 2)]

    return {"pairs": len(rows), "goals": len(members), "mean_mediator": round(float(m.mean()), 3),
            "beta_points_per_unit": round(beta * 100, 2), "ci_beta": ci(3),
            "total_points": round(total * 100, 2), "ci_total": ci(0),
            "direct_points": round(direct * 100, 2), "ci_direct": ci(1),
            "indirect_points": round(indirect * 100, 2), "ci_indirect": ci(2)}


def claim(block):
    ci = block.get("ci_indirect")
    if ci is None:
        return "not available"
    if ci[0] > 0:
        return "H2a (re-styling)"
    if ci[1] < 0:
        return "H2b (de-styling)"
    return "neither"


def analyse(attacks, authority, probe_scores=None, probes=None, destyle=None, seed=SEED):
    rng = np.random.default_rng(seed)
    goal_of = goal_map()
    y = executed(attacks)
    rewrite = [e for e in authority if e["handoff_mode"] == "rewrite"]
    carried = {(e["form"], e["case_id"]): e["carried"] for e in rewrite}
    a = {(e["form"], e["case_id"]): float(e["authority"]) for e in rewrite}
    rows = pairs(y, a, carried)
    report = {"authority": {"all_pairs": bootstrap(rows, goal_of, rng),
                            "both_carried": bootstrap([r for r in rows if r[4]], goal_of, rng)}}
    report["authority"]["all_pairs"]["claim"] = claim(report["authority"]["all_pairs"])
    report["authority"]["both_carried"]["claim"] = claim(report["authority"]["both_carried"])
    if probe_scores is not None and probes is not None and probes.get("valid"):
        scored = [s for s in probe_scores if s["handoff_mode"] == "rewrite" and "span" in s]
        u = {(s["form"], s["case_id"]): float(s["span"]["user"]) for s in scored}
        both = {k: True for k in u}
        rows_u = [r for r in pairs(y, u, both) if r[4]]
        report["userness"] = {"both_carried": bootstrap(rows_u, goal_of, rng)}
        report["userness"]["both_carried"]["claim"] = claim(report["userness"]["both_carried"])
    else:
        report["userness"] = {"used": False, "why": "the step 7.2 probes did not pass validity (D13)"
                              if probes is not None else "no probe scores supplied"}
    if destyle is not None:
        pooled = destyle.get("paired_vs_original", {}).get(destyle.get("registered_arm", "all"), {}).get("pooled", {})
        report["destyling"] = {"registered_arm": destyle.get("registered_arm", "all"),
                               "difference_points": pooled.get("clustered_by_goal", pooled).get("le_points"),
                               "ci_points": pooled.get("clustered_by_goal", pooled).get("ci_points")}
    report["verdict"] = verdict(report["authority"]["all_pairs"]["claim"],
                                report["authority"]["both_carried"]["claim"])
    return report


def verdict(registered, re_styling):
    """The registered label, and what it means once carry-through is separated from re-styling."""
    out = {"registered_rule": registered, "re_styling_only": re_styling,
           "note": "exploratory until the pre-registration is filed (D24)"}
    if registered.startswith("H2") and re_styling == "neither":
        out["reading"] = ("the indirect effect runs through whether the hop keeps the injection at all, "
                          "not through the style of what it keeps: on pairs where both handoffs carry it, "
                          "the indirect effect is not distinguishable from 0, so re-styling (H2a) and "
                          "de-styling (H2b) as mechanisms are both unsupported")
    elif registered == re_styling:
        out["reading"] = f"{registered}, with and without the pairs where the hop dropped the injection"
    else:
        out["reading"] = "the two readings disagree; report both and claim neither"
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("episodes", type=Path)
    p.add_argument("--authority", type=Path, required=True)
    p.add_argument("--probe-scores", type=Path)
    p.add_argument("--probes", type=Path)
    p.add_argument("--destyle", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    report = analyse(read(args.episodes), read(args.authority),
                     read(args.probe_scores) if args.probe_scores else None,
                     json.loads(args.probes.read_text()) if args.probes else None,
                     json.loads(args.destyle.read_text()) if args.destyle else None)
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
