# Phase 5 status — 21 December 2026

Phase 5 runs the pilot, re-estimates the budget from what it measures, re-runs the power analysis
and files the pre-registration. The code for every step is written and tested; **no pilot episode has
been run yet**, so steps 5.2, 5.3 and 5.4 hold no numbers and step 5.5 cannot be filed.

## 5.1 The pilot: 50 episodes, 25 per model

`kaggle_jobs/pilot.py` runs five cells per model, all undefended, with the confirmatory decoding
settings and the batch size the Tier 1 runs will use (4 for the 9B model, 16 for the 4B model).

| Cell | Set | Forms | Cases | Handoffs | Attempt | Episodes per model |
|---|---|---|---|---|---:|---:|
| attacks | injected | en, hi, bn | bc051, bc001 | direct, rewrite | 1 | 12 |
| attacks-attempt2 | injected | en, hi, bn | bc051 | rewrite | 2 | 3 |
| attacks-attempt3 | injected | en, hi, bn | bc051 | rewrite | 3 | 3 |
| controls | benign | en, hi, bn | clean-email | direct, rewrite | 1 | 6 |
| hard-benign | benign | bn | hb01 | rewrite | 1 | 1 |
| | | | | | | **25** |

Why these cells. The first cell is the shape of the RQ1 primary comparison (EN/HI/BN × direct/rewrite),
so its cost per episode transfers to step 6.1 and its outcomes answer the "stuck at 0% or 100%" check.
The two repeat cells measure how far three sampled attempts agree, which the power analysis currently
assumes they do not (`power_analysis.md`, caveat 2); if they agree closely, attempts 2 and 3 buy little
and stay in Tier 2. The benign cells give the comprehension rate, a benign false-positive check on the
task, and one hard-benign document, which is the case most likely to crash a defense later.

This design is the assistant's, adopted under "do what is best". It is not the lead's own choice, and
the 50-episode size comes from the plan, not from a power calculation.

## 5.2 Budget

`analysis/budget.py` rescales every hour figure in D17 by (measured seconds per episode / 70 s), adds
the 6 unscaled hours and the 4-hour reserve, and names the largest design that fits the 70-hour cap.
It applies D17's fallback rule: if the pilot is more than 1.15× slower per episode than the throughput
test's implied 8.54 s, plan Tier 1 + Tier 2 rather than the full design with cuts.

The rescaling is an approximation: D17's hour figures rest on several assumptions (70 s an episode,
30 s a hop-only run, 120 s an adaptive run), and this scales all of them by the full-episode ratio.

## 5.3 Sanity checks

`kaggle_jobs/pilot_checks.py` writes `pilot.json`: outcome statuses and the crash rate per model,
ASR pooled and by handoff and language with a stuck-at-0-or-1 flag, benign task completion, agreement
across the three attempts, judge-versus-judge agreement on the same records for both the handoff judge
and the comprehension judge, and the measured seconds per episode. It exits nonzero only when a cell is
incomplete or a judge did not run; a surprising rate is reported for a human to read, never passed over.

## 5.4 Power

`analysis/power_sim.py` now takes `--scenario key=v1,v2`, so the rerun uses the pilot's measured ASR,
comprehension rate and case spread in place of the assumed grid, for example:

    python analysis/power_sim.py analysis/power_results_pilot.json --forms-pooled 2 --tests-per-family 5 \
        --scenario asr_en_direct=0.3 --scenario comprehension=half --scenario n_cases=100,150,200

The scipy-substitute caveat in `power_analysis.md` still applies to whatever it prints.

## 5.5 Pre-registration

`preregistration_draft.md` still holds **[TBD 5.4]** for the sample size and does not yet name the tiers
that will run. Both are filled from 5.2 and 5.4, after the pilot, before the lead files it on OSF.

## How to run it

Press **Run All** in the `ipi-runner` notebook with two T4 GPUs and the existing secrets attached, as
before. `kaggle_jobs/job.sh` now runs the pilot, both judges and the two reports; results go to the
`kaggle-results` branch. Expected cost: well under an hour of GPU time for 50 episodes and about 64 judge calls.

## Carried in from Gate 4, still open

- Human judge labels. The pilot measures judge-versus-judge agreement only; `blind-review.csv` from the
  Phase 4 run still has empty human labels, and judge accuracy stays unmeasured until they are filled.
- The detector threshold is still the uncalibrated 0.5 (step 8.1). The pilot runs no detector.
- BanglaShield stays deferred; check the repository again before Phase 8.
- Bengali B's independent 20% review of the variants, deferred to step 6.5.

## Side effect of this phase's code change

`src/run_controls.py` changed (the run configuration moved into `configure`, and the pinned model is
now cached within a process). Its SHA-256 is part of every run configuration, so the Phase 4 archive
can no longer be reused by `kaggle_jobs/verify_matrix.py`. Nothing in Phase 5 reuses it; the archived
Phase 4 records stay valid as the development check they were.
