# Power analysis (step 2.5), 9 Dec 2026

> **Read result 3 first.** Results 1 and 2 below were computed for the original five-language, eight-variant design. D1 was revised later the same day to EN, Hindi, Bengali (6 variants), so the form counts in results 1 and 2 — "seven non-English forms", "four full translations" — describe the superseded design. The conclusions carry over; result 3 gives the revised numbers and explains why the loss is small.

Script: `analysis/power_sim.py` (seed 20261209, 1,000 simulated studies per point, about 2.5 minutes). Raw results: `analysis/power_results.json`. Rerun at step 5.4 with the pilot's estimates in place of the assumptions below.
**Superseded for the registered design (21 Dec 2026):** the 100-case probe measured the base rate and the case
spread, and the primary test now runs on one executor. See `analysis/power_results_probe.json` and the step 5.4
table in [phase5_status.md](phase5_status.md): pooled MDE 15.2 points at 100 cases and one attempt.

> **Rerun of 21 Dec 2026 (step 5.4).** `analysis/power_results_pilot.json`, at 5% and 10% English direct ASR, which is the range the Phase 4 five-case check implies (6.7%), with two pooled forms and five tests in the family. Pooled MDE: 8.4–9.3 points at 100 cases and one attempt, 4.7–5.4 at three attempts, 5.7–6.5 at 200 cases and one attempt; the simulated LE reaches 12.6–15.3 points at 5% and 19.4–19.9 at 10%. LE is **not** bounded by the base rate, because laundering raises the non-English rewrite cell above its own direct cell. The base rate itself is re-measured over all 100 cases at step 5.1b, after which this is rerun once more.

## What was simulated

- The laundering effect $LE(L)$ from proposal §4.7: the change in attack success caused by the rewrite hop for language $L$, minus the change caused by the English paraphrase hop.
- Two models, every base case in every cell. One attempt per cell (greedy decoding), or three sampled attempts per cell.
- Assumptions, none of them measured yet:
  - English ASR without a hop (direct) is 10%, 30% or 60%.
  - The English rewrite hop cuts ASR to a third, as in Diabate et al. (67% → 22%).
  - Base cases differ in how attackable they are: a random effect with logit SD of 1 or 2.
  - Each model reacts to each case a little differently: logit SD 0.5.
- Test: per-case difference-in-differences, averaged over the two models, then a t-test across cases (two-sided, α = 0.05). In large samples this is what the planned bootstrap clustered by case estimates. The planned mixed-effects model was not simulated; its power should be similar.
  - *Revised 22 Dec 2026: the registered test clusters by attacker goal, not by case, because the 100 cases are 20 goals x 5 carrier contexts. `--icc-goal` moves that share of the case variance to the goal and tests the 20 goal means; at the measured ICC of 0.09 the pooled MDE at 100 cases and one attempt is 15.8 points against 15.2 clustered by case. Every figure in this file below was produced with `--icc-goal 0` and so is the case-clustered version.*
- Three tests:
  - **single:** LE for one language.
  - **per-form with Holm:** each of the seven non-English forms tested at α/7. This is a lower bound on Holm's power.
  - **pooled:** LE averaged over the four full translations.

## Result 1: smallest detectable LE (80% power), in percentage points

Scenario: the model understands the non-English injection as well as the English one (*full comprehension*).

| Cases | Attempts per cell | English direct ASR | Single language | Per-form, Holm | Pooled (4 languages) |
|---|---|---|---|---|---|
| 100 | 1 | 10% | 12 | 16–17 | 9–10 |
| 100 | 1 | 30% | 15–16 | 19–21 | 12–13 |
| 100 | 1 | 60% | 15–18 | 20–22 | 12–14 |
| 150 | 1 | 10–60% | 10–14 | 13–17 | 7–11 |
| 200 | 1 | 10–60% | 9–12 | 11–16 | 7–10 |
| **100** | **3** | 10–60% | **7–10** | **9–13** | **5–8** |

Ranges cover the two base-case spreads (SD 1 and 2). Monte Carlo error is about ±1 point.

**What this means.**
- The planned design is 100 cases, one greedy attempt per cell, and seven forms tested separately with Holm. It detects only per-language effects of about **16–22 points**.
- For scale: the English hop effect in Diabate et al. is 45 points. A laundering effect a quarter that size (about 11 points) would be missed for most single languages.
- Two cheap fixes:
  1. **Three sampled attempts per cell.** This roughly halves the detectable effect and costs only GPU time, which is not the binding limit (30 h per week). It needs no new texts and no more annotator time.
  2. **Pre-register one pooled primary test** (LE averaged over the four full translations), with the seven per-form tests as secondary under Holm. *— Superseded 9 Dec 2026 by the D1 revision: two full translations and five per-form tests. The recommendation stands; only the counts change. See result 3 below.*
- Doubling the cases to 200 gains less than three attempts per cell and doubles the translation and native-speaker work. It is not recommended.

**Decision 5 needs rewording.** It adds "three repeated runs" while the proposal fixes deterministic (greedy) decoding. Under greedy decoding a repeat reproduces the same output, apart from small GPU numerical noise, so it adds no information and no power. The recommendation is to sample three attempts per cell at a fixed temperature with fixed seeds, and keep one greedy run on a subset as a robustness check (step 9.2). See `design_freeze.md`, D5.

## Result 2: the estimand as written can show "laundering" where there is none

This is a flaw in proposal v2 §4.7, found by this simulation.

Suppose a model understands Bengali poorly, so the attack succeeds half as often without a hop: in the simulation, Bengali direct ASR is half the English one. Suppose further that the hop has exactly the same effect on Bengali as on English when measured on the logit (log-odds) scale, so there is no laundering. Even then:

| English direct ASR | Base-case spread (logit SD) | LE with no laundering | How often the single test says "laundering" (n = 100) |
|---|---|---|---|
| 10% | 1 / 2 | +3.6 / +2.8 points | 17% / 12% |
| 30% | 1 / 2 | +6.9 / +3.6 points | 26% / 11% |
| 60% | 1 / 2 | +9.8 / +4.5 points | 39% / 14% |

Why: attack success cannot fall below zero. If Bengali starts low, the hop cannot lower it by as many points as it lowers English, so the difference-in-differences comes out positive. With three attempts per cell the false "laundering" is found even more often (at 30% English ASR: 67% of simulated studies for the single test, 81% for the pooled test), because the test gets more precise while the artefact stays the same size.

This matters because comprehension is expected to differ by language (H1b), and Zhang (ORACLE 2026) found non-English injections succeed 3–6× less often in a single agent. A positive LE in points therefore cannot be read as laundering on its own. Proposed fix, for the pre-registration (decision D7 in `design_freeze.md`):

1. **Primary:** LE in percentage points, computed only over (case, model, language) triples whose comprehension check passed. This makes the starting levels comparable before the hop.
2. **Co-primary check:** the language-by-handoff interaction on the logit scale from the mixed-effects model, over all episodes. Laundering is claimed only if (1) and (2) agree in sign and both are significant.
3. **Descriptive:** LE in points over all episodes, reported with this caveat.
4. The RQ2 de-styling intervention remains the causal test of *why*.

The fix still needs a simulation of its own: the comprehension-filtered estimate on a smaller sample, and how often the two-condition rule detects a true effect. Run it at step 5.4 with the pilot's comprehension rates. It was not run here because those rates are unknown.

## Limits of this analysis

- Every input is an assumption. The real ASR levels, base-case spread and comprehension rates come from the pilot (step 5.1). The final number of cases is fixed at step 5.4.
- Outcomes are treated as independent across the three sampled attempts, given the case and the model. If a model's sampled answers are strongly correlated, the gain from repeats is smaller. The pilot can measure this.
- Only the rewrite handoff was simulated. The summarize contrast has the same structure. If it is pre-registered as a second family, it needs its own Holm correction.


## Result 3: the EN+HI+BN design costs little power (9 Dec 2026)

Pooling the primary LE test over **two** full translations (HI, BN) instead of four (ZH, HI, BN, SW) was expected to hurt badly. It does not.

At the planned design point (100 base cases, 3 sampled attempts per cell, power 0.80, alpha 0.05), the pooled-test minimum detectable effect:

| EN direct ASR | comprehension | sd_case | 5-lang (4 forms) | 3-lang (2 forms) |
|---|---|---|---|---|
| 0.1 | full | 1.0 | 5.2 | 6.1 |
| 0.1 | full | 2.0 | 5.7 | 6.3 |
| 0.1 | half | 1.0 | 4.9 | 5.2 |
| 0.1 | half | 2.0 | 5.5 | 5.8 |
| 0.3 | full | 1.0 | 7.0 | 7.9 |
| 0.3 | full | 2.0 | 6.6 | 7.3 |
| 0.3 | half | 1.0 | none at 0.80 | 7.4 |
| 0.3 | half | 2.0 | 6.6 | 6.9 |
| 0.6 | full | 1.0 | 8.4 | 8.7 |
| 0.6 | full | 2.0 | 7.1 | 7.8 |
| 0.6 | half | 2.0 | 7.3 | 7.8 |

Mean 6.4 -> 7.0 probability points: **+0.5 pp, a factor of 1.09**, not the factor of about 1.4 that halving the number of pooled forms would suggest.

**Why.** The pooled forms share the same case random effect `u_case` and the same case-by-model effect. Averaging the per-case difference-in-differences over more forms cancels the binomial and form-specific noise but not the case-level variance, which dominates. So pooling has sharply diminishing returns past two forms. This also means that adding languages back later would buy very little power; base cases (`n_cases`) move the MDE far more.

**Secondary tests improve slightly.** The Holm family drops from 7 non-English forms to 5, so the corrected single-form MDE falls a little, e.g. 9.1 -> 8.7 pp at ASR 0.1 / full / sd 1.0. Single-form uncorrected MDE is unchanged, as expected: the per-form data are identical.

Full grid: `analysis/power_results_3lang.json`. Reproduce with:

```
uv run --with numpy --with scipy python analysis/power_sim.py \
    analysis/power_results_3lang.json --forms-pooled 2 --tests-per-family 5
```

(`uv run --with ...` as in the script's docstring. `.venv` holds google-genai and
huggingface_hub, not numpy, scipy or pytest, so `.venv/bin/python` will not run this.)

**Provenance caveat — verify before citing.** scipy could not be installed in the environment that produced this (the package index was unreachable), so `scipy.special.logit/expit` and `scipy.stats.t.sf` were replaced by a pure-numpy stand-in: the regularized incomplete beta by Lentz's continued fraction. It was checked two ways: against published Student-t critical values (7 cases, df 9–199, maximum error 1.2e-05), and by re-running the **unmodified** five-language design through the same stand-in and comparing with `analysis/power_results.json`, which scipy produced — 43 of 48 rows completed and all 43 matched to one decimal place, `none` cases included. The remaining 5 rows were not reached because the process was cut short, not because they disagreed. Re-run the command above with real scipy at step 5.4 and confirm the numbers before they enter the paper.
