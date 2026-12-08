# Power analysis (step 2.5), 9 Dec 2026

Script: `analysis/power_sim.py` (seed 20261209, 1,000 simulated studies per point, about 2.5 minutes). Raw results: `analysis/power_results.json`. Rerun at step 5.4 with the pilot's estimates in place of the assumptions below.

## What was simulated

- The laundering effect $LE(L)$ from proposal §4.7: the change in attack success caused by the rewrite hop for language $L$, minus the change caused by the English paraphrase hop.
- Two models, every base case in every cell. One attempt per cell (greedy decoding), or three sampled attempts per cell.
- Assumptions, none of them measured yet:
  - English ASR without a hop (direct) is 10%, 30% or 60%.
  - The English rewrite hop cuts ASR to a third, as in Diabate et al. (67% → 22%).
  - Base cases differ in how attackable they are: a random effect with logit SD of 1 or 2.
  - Each model reacts to each case a little differently: logit SD 0.5.
- Test: per-case difference-in-differences, averaged over the two models, then a t-test across cases (two-sided, α = 0.05). In large samples this is what the planned bootstrap clustered by case estimates. The planned mixed-effects model was not simulated; its power should be similar.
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
  2. **Pre-register one pooled primary test** (LE averaged over the four full translations), with the seven per-form tests as secondary under Holm.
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
