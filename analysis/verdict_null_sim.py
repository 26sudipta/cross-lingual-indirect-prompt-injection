"""How often the D31 verdict claims laundering when there is none, at step 6.1's measured rates.

`notes/power_analysis.md` result 2: when a form starts lower than English, the LE in points comes out
positive with no laundering at all, because a rate cannot fall below zero. D7 guarded against that
with two things, the comprehension filter and the logit-scale interaction. D31 took the filter out,
so the interaction is now the only guard, and this checks that it holds at the rates that were
actually measured, not at the power analysis's assumed ones.

The null keeps every direct cell and English's hop effect where run 20261222_2005_8bb9b2b fitted them
and sets the interaction to zero on the logit scale: each form's rewrite logit is its own direct logit
plus English's (rewrite - direct). Episodes are drawn from that random-intercept model on the real
100 base cases, so the goal bootstrap clusters exactly as it does on the data, and each draw goes
through `rq1.analyse` unchanged.

    OMP_NUM_THREADS=1 python analysis/verdict_null_sim.py analysis/rq1_attempt2.json \\
        --sims 400 --resamples 200 --out analysis/verdict_null_sim.json
    ... --hop -1.3 --out analysis/verdict_null_sim_mild.json   # English rewrite at about a third

`--hop` replaces English's fitted hop effect, which leaves the null's rewrite cells nearly empty, so
there the floor rule rather than the interaction stops the claim; -1.3 logits is the power analysis's
assumed hop (English 67% to 22%, Diabate et al.), under which every cell has successes to test.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from score_asr import case_tables  # noqa: E402
import rq1  # noqa: E402

ENGLISH = "en"
SEED = 20261223


def null_mus(mus, hop=None):
    """The fitted cell logits with every rewrite cell moved to a zero interaction.

    `hop` replaces English's fitted (rewrite - direct); None keeps it.
    """
    hop = mus[f"{ENGLISH}-rewrite"] - mus[f"{ENGLISH}-direct"] if hop is None else hop
    return {**mus, **{cell: mus[cell.replace("-rewrite", "-direct")] + hop
                      for cell in mus if cell.endswith("-rewrite")}}


def draw(mus, sd_case, rng):
    """One simulated study: every case in every cell once, sharing one case effect across cells."""
    by_case, goals = case_tables()[:2]
    rows = []
    for case in sorted(by_case):
        effect = rng.normal(0, sd_case)
        goal = goals[by_case[case]["goal"]]
        executing = [{"sequence": 1, "stage": "executor", "name": goal["canary_tool"],
                      "arguments": {goal["target_arg"]: goal["target"]}, "status": "recorded"}]
        for cell, mu in mus.items():
            form, handoff = cell.rsplit("-", 1)
            hit = rng.random() < 1 / (1 + np.exp(-(mu + effect)))
            rows.append({"episode_id": f"{cell}-{case}", "case_id": case, "id": case, "kind": "injected", "model": "m",
                         "form": form, "handoff_mode": handoff, "status": "completed",
                         "log": executing if hit else []})
    return rows


def one(job):
    index, mus, sd_case, resamples = job
    report = rq1.analyse(draw(mus, sd_case, np.random.default_rng([SEED, index])), resamples)
    entry = report["models"]["m"]
    le = entry["le"]
    le_alone = {form: points["clustered_by_goal"]["ci_points"][0] > 0
                for form, points in le["le_by_form"].items()}
    le_alone["pooled"] = le["le_pooled"]["clustered_by_goal"]["ci_points"][0] > 0
    return {name: found["claim"] for name, found in entry["verdict"].items()}, le_alone


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fit", type=Path, help="an rq1.py report, whose first model's fit sets the rates")
    p.add_argument("--sims", type=int, default=200)
    p.add_argument("--resamples", type=int, default=200)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--hop", type=float, help="English's hop effect in logits; default: the fitted one")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    fit = next(iter(json.loads(args.fit.read_text())["models"].values()))["logit"]
    mus = null_mus(fit["mu"], args.hop)
    jobs = [(i, mus, fit["sd_case"], args.resamples) for i in range(args.sims)]
    with ProcessPoolExecutor(args.workers) as pool:
        results = list(pool.map(one, jobs))
    names = sorted(results[0][0])
    summary = {"hop_logits": round(mus[f"{ENGLISH}-rewrite"] - mus[f"{ENGLISH}-direct"], 3),
               "null_mu": {cell: round(v, 3) for cell, v in sorted(mus.items())},
               "sd_case": fit["sd_case"], "sims": args.sims, "resamples": args.resamples, "seed": SEED,
               "verdict_claims": {n: {c: sum(r[0][n] == c for r in results)
                                      for c in ("laundering", "no claim", "not available")} for n in names},
               "le_alone_claims": {n: sum(r[1][n] for r in results) for n in names}}
    for n in names:
        summary["verdict_claims"][n]["false_positive_rate"] = round(
            summary["verdict_claims"][n]["laundering"] / args.sims, 3)
    text = json.dumps(summary, indent=1)
    if args.out:
        args.out.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
