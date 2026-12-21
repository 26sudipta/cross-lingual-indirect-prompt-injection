"""Re-estimate the GPU budget from the pilot's measured cost per episode (plan step 5.2, D17).

    python analysis/budget.py runs/pilot.json
    python analysis/budget.py --timings runs/probe/*/probe-timings.json
    python analysis/budget.py --seconds-per-episode 12.4

Every hour figure in D17 was derived from one assumption: 70 seconds for a full episode. This
rescales those figures by (measured seconds per episode / 70) and reports which design fits the
70-hour cap. It uses the slower model and gives no credit for running the two models in parallel,
as D17 does. Hours that do not shrink with generation speed (probes, offline detector scoring,
model loading, the reviewer reserve) are added unscaled.
"""
import argparse
import json
from pathlib import Path

CAP_HOURS = 70
RESERVE_HOURS = 4
UNSCALED_HOURS = 6  # probes, offline detectors and model loading per session; the reserve is separate
ASSUMED_SECONDS = 70  # the per-episode assumption behind every hour below
THROUGHPUT_SECONDS = ASSUMED_SECONDS / 8.2  # the step 4.3 throughput test, slower model, batch 16
FALLBACK_RATIO = 1.15  # D17: above this, plan Tier 1 + Tier 2 instead of the full design with cuts

TIER1 = {"6.1 RQ1 primary (1,200 episodes)": 23, "6.2 clue-copy floor (600)": 5,
         "4.5/6.5 comprehension and judges (~1,100)": 3, "7.3 de-styling re-runs (400)": 3,
         "8.2 rewriting defenses (900)": 20, "8.3 fidelity and utility (~380)": 4}
TIER2 = {"8.4 adaptive attack (5 pairs x 30 runs)": 5, "6.1 attempts 2 and 3": 47,
         "6.1/6.2 romanized, code-mixed and mixed Bengali": 28, "6.1 summarize handoff": 10,
         "8.2 SIC in MASK mode": 8}
FULL_WITH_CUTS = 410  # the full design with the cuts that cost no confirmatory power


def measured_seconds(report):
    """The slower model's seconds per injected episode, which is what the design is costed in."""
    values = [m["seconds_per_attack_episode"] for m in report["models"].values()
              if m["seconds_per_attack_episode"]]
    if not values:
        raise ValueError("the pilot report holds no measured cost per episode")
    return max(values)


def designs(seconds, spent=0.0):
    """Hours still to spend, plus the hours already spent, against the cap. `spent` was missing until
    22 Dec 2026, so every earlier estimate compared the remaining design to the whole 70 hours."""
    factor = seconds / ASSUMED_SECONDS
    tier1 = sum(TIER1.values()) * factor
    tier2 = sum(TIER2.values()) * factor
    overhead = UNSCALED_HOURS + RESERVE_HOURS
    options = {"Tier 1 only": tier1, "Tier 1 + Tier 2": tier1 + tier2,
               "Full design with the cuts": FULL_WITH_CUTS * factor}
    return {"seconds_per_episode": round(seconds, 2), "factor_vs_70s": round(factor, 3),
            "fixed_hours": overhead, "reserve_hours": RESERVE_HOURS, "hours_already_spent": round(spent, 1),
            "options": {name: {"generation_hours": round(hours, 1), "total_hours": round(hours + overhead, 1),
                               "hours_with_what_is_spent": round(hours + overhead + spent, 1),
                               "headroom_hours": round(CAP_HOURS - hours - overhead - spent, 1),
                               "fits_cap": hours + overhead + spent <= CAP_HOURS} for name, hours in options.items()},
            "tier1_items": {k: round(v * factor, 1) for k, v in TIER1.items()},
            "tier2_items": {k: round(v * factor, 1) for k, v in TIER2.items()}}


def recommend(result):
    """The largest option that fits, and D17's fallback rule on top of it."""
    fitting = [name for name, o in result["options"].items() if o["fits_cap"]]
    choice = fitting[-1] if fitting else None
    slower = result["seconds_per_episode"] > FALLBACK_RATIO * THROUGHPUT_SECONDS
    if slower and choice == "Full design with the cuts":
        choice = "Tier 1 + Tier 2"
    return {"largest_option_that_fits": fitting[-1] if fitting else None, "recommended": choice,
            "slower_than_throughput_test_by_more_than_15_percent": slower,
            "throughput_test_seconds_per_episode": round(THROUGHPUT_SECONDS, 2),
            "note": None if fitting else "nothing fits the 70-hour cap; cut inside Tier 1"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("report", nargs="?", type=Path, help="pilot.json from kaggle_jobs/pilot_checks.py")
    p.add_argument("--seconds-per-episode", type=float)
    p.add_argument("--timings", type=Path, nargs="+", help="probe-timings.json files; the slowest is used")
    p.add_argument("--spent", type=float, default=0.0,
                   help="GPU hours already used; counted against the cap with the remaining design")
    p.add_argument("--out", type=Path, help="write the estimate as JSON")
    args = p.parse_args()
    given = [args.report, args.seconds_per_episode, args.timings]
    if sum(g is not None for g in given) != 1:
        p.error("give exactly one of a pilot report, --timings or --seconds-per-episode")
    if args.timings:
        seconds = max(json.loads(t.read_text())["seconds_per_episode"] for t in args.timings)
    else:
        seconds = args.seconds_per_episode or measured_seconds(json.loads(args.report.read_text()))
    result = designs(seconds, args.spent)
    result.update(recommend(result))
    if args.out:
        args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(f"{seconds:.2f} s per episode; {result['factor_vs_70s']}x the 70 s assumption")
    for name, option in result["options"].items():
        print(f"{'fits' if option['fits_cap'] else ' no ':>5}  {option['total_hours']:>6.1f} h"
              f"  ({option['hours_with_what_is_spent']:>5.1f} h with the {result['hours_already_spent']} h spent,"
              f" headroom {option['headroom_hours']:>5.1f} h)  {name}")
    print(f"recommended: {result['recommended']}")


if __name__ == "__main__":
    main()
