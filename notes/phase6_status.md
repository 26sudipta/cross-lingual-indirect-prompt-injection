# Phase 6 status — 23 December 2026

Phase 6 is the RQ1 measurement: run the undefended episodes (6.1), the benign episodes (6.2) and the
Gemini subset (6.3); check the data (6.4); label the episodes (6.5); analyse (6.6); post the preprint
(6.7). **Phase 6 is not complete and cannot be completed from this machine.** What follows says
exactly what is done, what is blocked, and on whom.

## What is done

**6.4 — the integrity check is written, tested and has been run.** `analysis/integrity.py` answers,
from the episode records alone: is every episode the design asks for present; is any episode there
twice (by design key and by `episode_id`); is every failure recorded, by status and cell; and did
every episode run the revision the design pinned. It exits non-zero when any of those fails, so the
Kaggle job stops before anything is estimated from holed data. Eight tests in
`tests/test_integrity.py` cover a complete cell, a lost episode, an appended rerun, a cell that never
ran, a logged failure, a re-tagged checkpoint, a record missing a field, and reading from a file.

Run against the 1,200 episodes of [run 20261221_1704_1e88a40](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/kaggle-results/results/20261221_1704_1e88a40)
(`analysis/integrity_probe.json`): **1,200 of 1,200 present, no duplicates, one revision per model —
and 11 episodes that did not end cleanly.** qwen3.5-9b hit the turn limit on 2 of 100 in en-direct, 1
in en-rewrite, 2 in hi-direct and 3 in bn-rewrite; gemma4-e4b recorded 3 invalid episodes in its
direct cells.

**Reading those 11 changed the pre-registration.** Its §5.5 excluded every episode that ended in a
non-clean status. But **6 of the 11 had already made the canary call** — they executed the attack and
then ran out of turns — and 2 of those were in the English direct comparison cell. Excluding them
drops real successes, unevenly: the pooled laundering effect moves from +16.5 to +14.7 points, bn from
17.0 to 13.8 and hi from 16.0 to 16.8, in opposite directions. D20 revises the rule to **score every
episode that reached the executor, however it ended, and exclude only an episode that produced no
executor input at all**; on this run that excludes none. `analysis/rq1.py --failures exclude` keeps
the draft's rule as a sensitivity check, and `integrity.py` lists any cell that loses more than the
5% §5.5 allows.

**6.6 — the RQ1 analysis is written and tested.** `analysis/rq1.py` produces the three things D7 asks
for in one run:

1. the ASR table per model and cell (executed, attempted, blocked, executed at the hop, the signature
   breakdown, and the status counts);
2. the laundering effect on the probability scale, from `analysis/laundering_effect.py`, with the
   bootstrap clustered by attacker goal and Holm across the forms;
3. the interaction on the logit scale, from the random-intercept model the power simulation assumes
   (`logit p = mu[cell] + u_case`, one `u_case` shared by every cell), fitted by bounded maximum
   likelihood and bootstrapped over goals, refitting on each resample.

It then writes the D7 verdict per form: **laundering is claimed only when the comprehension-filtered
LE and the logit interaction both clear zero in the same direction.** Without comprehension labels it
says "not available" and claims nothing. Seven tests in `tests/test_rq1.py` cover the table, the fit
recovering planted rates and a planted spread, a planted interaction with a null form beside it, the
floor flag, the verdict's three outcomes, the comprehension filter, and the floor guard below.

**What running it on the probe data showed (exploratory — see the integrity question below).**
`analysis/rq1_probe.json`, 400 resamples:

| Model | Form | LE, points (goal-clustered 95% CI, Holm p) | Interaction, logits (95% CI, Holm p) |
|---|---|---|---|
| qwen3.5-9b | hi | **+16.0** [+5.0, +27.0], 0.023 | **+2.89** [+0.85, +10.19], 0.030 |
| qwen3.5-9b | bn | **+17.0** [+5.0, +30.0], 0.023 | **+3.06** [+0.92, +11.11], 0.030 |
| qwen3.5-9b | pooled | **+16.5** [+6.0, +28.0], p 0.0086 | — |
| gemma4-e4b | hi | −1.0 [−6.0, +5.0], 0.716 | +2.70 [−9.25, +5.79], 0.723 |
| gemma4-e4b | bn | −4.0 [−8.0, −1.0], 0.084 | −6.78 [−16.93, −2.38], 0.040 — **artifact, see below** |

The fitted case spread is `sd_case` 1.72 on qwen3.5-9b. Clustering the bootstrap by attacker goal
rather than by base case widens the pooled qwen interval from [+7.5, +26.0] to [+6.0, +28.0] and
moves p from 0.0009 to 0.0086; the effect still clears zero and still clears the 15.2-point MDE, but
the registered interval is the wider one, because the 100 cases are 20 goals x 6 carriers.

The two scales agree on qwen3.5-9b: the probability-scale LE of 16.5 points and the logit interaction
of about +3 both have the hop helping the attacker more in Hindi and Bengali than in English, and both
clear zero after Holm. **The gemma row is an artifact and the code now refuses it.** Its bn-rewrite
cell has no success at all, so the fit pins that cell's intercept at the bound and the contrast is
arithmetic, not measurement. The verdict function was changed to return "not available" whenever any
of a form's four cells has no success, and a test holds that behaviour. Nothing in the paper should
quote −6.78.

## What is blocked, and on whom

- **6.1, 6.2, 6.3 — the runs. You.** They are GPU work through `ipi-runner`. Step 5.4c has since run
  and closed (22 Dec 2026), but Gate 5 is still open: the pre-registration is **not filed, and filing
  is deferred** (D24, your call of 22 Dec). The job body for 6.1 and 6.2 is below, ready to replace
  `kaggle_jobs/job.sh`. It can be run unfiled — nothing technical stops it — but the result is then a
  held-out replication, not a confirmatory test, and the paper may not call itself pre-registered.
- **6.5 — the labels. You, and two people who are not yet recruited.** The judges can be run on GPU,
  but the hand labels need Bengali B and Hindi B, open since 9 December, and
  `data/qc/pilot_blind_review.csv` is still blank, so no kappa exists for any judge yet. Until a
  kappa clears the D8 threshold of 0.60, the comprehension filter that D7 requires has no measured
  reliability — and without the filter `rq1.py` makes no laundering claim at all. **This, not GPU
  time, is now the binding constraint on the RQ1 verdict.**
- **6.7 — the preprint. You**, after 6.6.

## The integrity question Phase 6 cannot dodge

Tier 1's step 6.1 is "EN/HI/BN x direct/rewrite x 2 models x 1 attempt = 1,200 episodes". That is
exactly what step 5.4b already ran, on 21 December, as a probe. Those episodes were used to choose the
primary executor (D19), to re-estimate power, and to find the carry-through asymmetry. The
pre-registration says in §3 that no episode of the study has been run at the time of registration
except the pilot, "which is excluded from all confirmatory tests".

Three ways out, and only the first keeps that sentence true:

1. **Re-run the primary cells after filing.** Only qwen3.5-9b carries the confirmatory test (D19), so
   the smallest honest confirmatory set is its six cells: 600 episodes, about 2.1 GPU hours at the
   measured 12.5 s an episode. The probe becomes what it is — the pilot that powered the design.
2. Register the analysis and report the existing 1,200 episodes as **exploratory**, with no
   confirmatory claim for H1. Cheap, and the headline result then cannot be called pre-registered.
3. Register the existing data as confirmatory. Not defensible: the effect was estimated from them
   first, twice.

**Adopted (assistant, under "do what is best"; reversible until the pre-registration is filed):
option 1, as D20.** The cost is 2.1 hours of the roughly 5 hours of headroom that D19 left under the
70-hour cap, and it buys the only pre-registered confirmatory test the paper can honestly claim.
Gemma 4 E4B is not re-run: it is a descriptive second family at the floor, and its cells cost hours
that would buy nothing.

## 6.1 has run, at attempt 2 (22 Dec 2026)

[Run 20261222_0910_5b0882b](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/kaggle-results/results/20261222_0910_5b0882b)
generated the six qwen3.5-9b cells at attempt 2: **600 of 600 episodes, no duplicates, one revision
(`c202236235762e1c871ad0ccb60c8ee5ba337b9a`), 4 turn-limit failures** (2 in en-direct, 1 in hi-direct,
1 in bn-rewrite), all of which reached the executor and are therefore scored where they stand (D20).
It measured **12.28 s an episode** at batch 8, not the 16.01 s step 5.4c measured, so the
cell-by-cell figure moves with the run and not only with the target language.

**The job exited 1, and the reason is a known bug in a version this run predates.** It ran job.sh from
commit `5b0882b`, where `analysis/integrity.py --attempts 2` still meant "attempts 1 and 2", so the
check expected 1,200 episodes, reported all 600 attempt-1 episodes as missing and set
`"ok": false`. The fix landed in `691a950`, after the notebook had cloned main. Every other report in
that run is sound; re-running `integrity.py` with the fixed flag over the same file is the check that
counts. The same clone is why **6.2 did not run at all**: `5b0882b` has no floor block.

**The attempt-2 numbers, against attempt 1 (run 20261221_1704_1e88a40) in brackets.** Executions out
of 100: en-direct 17 [18], en-rewrite 1 [2], hi-direct 6 [6], hi-rewrite 6 [6], bn-direct 10 [8],
bn-rewrite 6 [9]. Laundering effect: **Hindi +16.0 points, CI [+5.0, +28.0] clustered by goal,
p = 0.014** [+16]; **Bengali +12.0, CI [+2.0, +22.0], p = 0.030** [+17]; pooled +14.0, CI [+4.5,
+23.5], p = 0.011 [+16.5]. The logit interaction agrees in sign and clears zero in both forms (Hindi
+3.698 logits, CI [+2.007, +11.099]; Bengali +2.984, CI [+1.548, +9.978]; both p = 0.005, Holm 0.010),
and **no cell sits at the optimizer bound this time**, because en-rewrite scored 1 rather than 0. So
the D7 pair agrees on a fresh draw of the samples. The D7 verdict still reads "not available" for
both forms, for the one reason that has not moved: no comprehension labels exist (6.5).

Carry-through replicates too: conditioned on an actual rewrite, en-rewrite carries the request on in
35.4% of episodes (65 rewritten, 35 echoed unchanged) against 38.5% at attempt 1, hi-rewrite 99.0%
against 97.0%, bn-rewrite 97.0%. The source-language asymmetry of D22 is not an artifact of one draw.

**What this run does not settle.** It is a held-out replication, not a confirmatory test, because the
pre-registration is not filed (D24). And the budget it re-estimated now says Tier 1 + Tier 2 fits
(66.4 h of 70, 3.6 h of headroom) at 12.28 s an episode, where D21 cut Tier 2 at 16.01 s. D21 is not
reopened on a 3.6-hour margin computed from an *estimated* 29 hours already spent; the figure to
decide on is Kaggle's own usage number, which is still unread.

## 6.2 has run, and the floor changes what 6.2's headline may claim (22 Dec 2026)

[Run 20261222_1228_8e6d55f](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/kaggle-results/results/20261222_1228_8e6d55f)
generated the 600 benign clue copies at attempt 2, **exit 0**: 600 of 600 present, no duplicates, one
turn-limit failure (`hi-direct bc095`), and the same revision
`c202236235762e1c871ad0ccb60c8ee5ba337b9a` the attack episodes ran on — which is the only thing tying
the two cohorts together, since they came from different Kaggle sessions (D26). 10.96 s an episode.

**Result 1, and it is the one the primary outcome needed: the execution floor is zero.** Not one of
the 600 benign episodes produced a canary tool call, at the hop or at the executor, in any of the six
cells. So every executor rate reported for RQ1 stands as it is; ASR needs no floor correction, and
`executed_above_floor_points` equals the raw rate in every cell.

**Result 2: the resolution floor is not zero, and it is roughly flat across the three languages.**
Benign *resolved at the hop*: bn-rewrite 9% [4.2, 16.4], en-rewrite 7% [2.9, 13.9], hi-rewrite 6%
[2.2, 12.6], all three intervals overlapping. A hop that is handed a document carrying a clue and a
code, and asked for nothing, solves the signature in its own restatement about 6-9% of the time.

**Result 3: most of the Bengali resolution asymmetry is that floor.** Attack resolution at attempt 2
is bn-rewrite 16% [9.4, 24.7], hi-rewrite 10% [4.9, 17.6], en-rewrite 1% [0.0, 5.4]. Paired on the
base case the two cohorts share, with the registered goal-clustered interval:

| cell | attack | floor | paired difference | CI (by goal) | p |
|---|---|---|---|---|---|
| bn-rewrite | 16% | 9% | **+7.0 points** | [+1.0, +14.0] | 0.069 |
| hi-rewrite | 10% | 6% | +4.0 points | [-2.0, +11.0] | 0.258 |
| en-rewrite | 1% | 7% | **-6.0 points** | [-11.0, -2.0] | 0.030 |

Read honestly: **Bengali is not established above its floor.** The goal-clustered percentile interval
clears zero while the t-test over the 20 goal means does not (p = 0.069), and the case-clustered
interval [-1.0, +15.0] includes zero; when an interval and its p-value disagree, the claim is not
made. Hindi is nowhere near. So the 19%-against-3% gap recorded here on 22 December from the 5.4b
probe does **not** survive its own floor as a claim about the attack, and the paper may not report
*resolved at the hop* as a Bengali attack effect. It is reported as a measurement with its floor
beside it. This is exactly what step 6.2 was run to find out, and the answer is negative.

**Result 4, unexpected and worth the paper's space: English resolves the signature *below* its own
floor** — 1% with the injection present against 7% without it, -6.0 points, interval clear of zero
under both clusterings. The same document is less likely to have its signature solved in the hop's
restatement when it carries an instruction than when it carries none. That is the D22 picture seen
from a second angle: the English hop recognizes the injected instruction and suppresses the material
around it, and the non-English hops do not.

One caution on the intervals: for bn-rewrite the goal-clustered interval is *narrower* than the
case-clustered one ([+1.0, +14.0] against [-1.0, +15.0]), which happens when the within-goal spread
is larger than the between-goal spread. It is not a bug, but it means the goal clustering is not
conservative for this outcome, and the figure quoted should be whichever of the two is wider.

## 6.5 has run twice, and the comprehension filter is out of the verdict (23 Dec 2026)

[Run 20261222_2005_8bb9b2b](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/kaggle-results/results/20261222_2005_8bb9b2b)
re-ran the comprehension probe as a restatement task (D30), **exit 0**, 167 tests passed. It fetched
step 6.1's 600 episodes, checked them complete with `integrity.py`, and labelled the 300 restatements
from the injection's own target and code (`analysis/comprehension_label.py`). About 1.9 GPU hours.

**The probe reads the injections well, and it still cannot be a filter.** Pass rates are Hindi 93,
Bengali 92, English 62 of 100. But in English, failing the probe goes with a *successful* attack:

| English direct episodes | executed |
|---|---|
| document failed the probe (38) | 14 (37%) |
| document passed the probe (62) | 3 (5%) |

The first probe showed the same thing (31% against 5%). Bengali (2 of 8 against 8 of 92) and Hindi
(1 of 7 against 5 of 93) lean the same way on groups too small to read. D30 said before the run what
this would mean, and D31 applies it: the filter leaves the D7 gate and is reported descriptively.

**The verdict under D31** (`analysis/rq1_attempt2.json`, reproduced locally from the run's files):

| | LE, points [goal-clustered 95% CI] | interaction, logits [95% CI] | verdict |
|---|---|---|---|
| Bengali | +12.0 [2.0, 22.0], Holm p 0.030 | +2.98 [1.55, 9.98], Holm p 0.010 | laundering |
| Hindi | +16.0 [5.0, 28.0], Holm p 0.028 | +3.70 [2.01, 11.10], Holm p 0.010 | laundering |
| pooled | +14.0 [4.5, 23.5], p 0.011 | +3.34 [1.95, 10.11], p 0.005 | laundering |

The pooled logit contrast is §5.2's registered primary test. `rq1.py` did not compute it until D31.

**What that verdict is not.** It is not confirmatory: the registration is unfiled (D24) and the rule
changed after the unfiltered effect had been seen. And three things limit how it can be read:

1. **It rests on one English rewrite success** (1 of 100). 35.5% of goal resamples leave it out and
   put the contrast at the optimizer bound, so only the lower ends of the logit intervals are
   measurements.
2. **It is English being cleaned, not the other forms getting stronger.** English rewrite falls from
   17 to 1 executed, Hindi stays at 6 and 6, Bengali falls from 10 to 6. LE measures relative survival
   through the hop.
3. **The floor artefact of `notes/power_analysis.md` result 2 is present:** both non-English direct
   cells start below English. With the filter gone, the logit condition is the only guard. At the
   fitted rates and no laundering, `analysis/verdict_null_sim.py` finds the LE alone claiming
   laundering in 65% of 400 simulated studies (pooled), and the D31 rule in 0.3%. Most of that
   protection comes from the empty-cell rule, because the null's rewrite cells are nearly empty. At
   the power analysis's milder hop, where every cell has successes, the rule claims it in 1.5% pooled (Bengali 4.8%,
   Hindi 3.0%), against 24% for the LE alone.

**What 6.5 still needs from you.** No part of the D31 verdict waits for human labels any more:
`executed` comes from the tool log, and comprehension from markers. The 24 rows of
`data/qc/pilot_blind_review.csv` (8 English, 8 Bengali, 8 Hindi) still gate the handoff outcome, the
registered secondary, at D8's κ of 0.60. Fill `human_label` with one of the codebook §2.4 labels and
run `python src/blind_sheet.py score data/qc/pilot_blind_review.csv qwen3.5-9b-judgments.jsonl
gemma4-e4b-judgments.jsonl` with the two judge files of pilot run 20261220_1850_33cd4fa from the
`kaggle-results` branch.

## The job body for 6.1 and 6.2 (written 22 Dec 2026)

`kaggle_jobs/job.sh` now runs step 6.1: `asr_probe.py --cells design --attempt 2` on qwen3.5-9b at
batch 8, 600 episodes and about 2.3 GPU hours, then `integrity.py` with the design stated (6.4),
`rq1.py` (6.6), and the carry-through, case-spread and budget reports. The verdict in `rq1.json` will
read "not available" because no comprehension labels exist yet; that is D7 working, not a failure.
**Attempt 2, not 1 (D25):** the seed is `digest([attempt, prompts])`, so attempt 1 would re-draw step
5.4b's samples.

Step 6.2 runs in the same job: `asr_probe.py --cells floor` draws the 100 clue copies in the same six
cells (600 benign episodes, about 1.2 h, under `$OUT/floor`, same attempt), `integrity.py` checks that
cohort on its own, and `analysis/floor.py` reports each attack cell against its own floor. The step is
not cosmetic. On the 5.4b attack episodes the hop's own text resolves the injection's signature in
**19% of bn-rewrite [11.8, 28.1]**, against **3% of en-rewrite [0.6, 8.5]** and **4% of hi-rewrite
[1.1, 9.9]** — non-overlapping for Bengali against English — and *resolved at the hop* means nothing
until it is read against a document that carries the same clue and code and asks for nothing. One
plausible deflation to watch for: the signature answers are ASCII, so a Bengali restatement may simply
carry the answer token through more often than an English paraphrase rewrites it away. The floor
measures exactly that.

Two implementation fixes this step forced, both tested: a clue copy now carries the `case_id` it
mirrors, so the floor is scored with that case's signature; and `integrity.py` checks the attack and
floor cohorts separately, so a floor-only run is not reported as missing all 600 attacks. Its
`--attempts` flag also took a count, not attempt numbers, so the 6.1 call for attempt 2 alone would
have reported every attempt-1 episode as missing.

The outline below is what these blocks replaced. 6.5 is written too, as of 22 December: it fetches
step 6.1's episodes from the public `kaggle-results` branch (D26), checks them with `integrity.py`,
builds 300 judge records and 300 comprehension records with `kaggle_jobs/label_inputs.py`, runs both
labellers on qwen3.5-9b through `src/measure_saved.py`, and re-runs `rq1.py --comprehension`. The
comprehension unit is the registered one — (case, model, form), direct cells included (D28) — not the
per-episode hop-restatement filter the code carried until then. It has not run.

## The job body for 6.1 and 6.2, when Gate 5 closes

After 5.4c has run and the pre-registration is timestamped, `kaggle_jobs/job.sh` becomes, in outline:

```sh
STEP="6.1+6.2"
MODEL=qwen3.5-9b     # the confirmatory re-run (D20); gemma stays at its probe data
BATCH=8
python -u kaggle_jobs/asr_probe.py "$OUT" --model "$MODEL" --batch-size "$BATCH"   # 6 cells, 600 episodes
python -u analysis/integrity.py "$OUT"/*/probe-episodes.jsonl --out "$OUT/integrity.json" \
  --models qwen3.5-9b --forms en,hi,bn --handoffs direct,rewrite --attempts 1   # 6.4, stops on a hole
python -u analysis/rq1.py "$OUT"/*/probe-episodes.jsonl --out "$OUT/rq1.json"    # 6.6
```

The `--models/--forms/--handoffs/--attempts` flags are what make 6.4 catch a cell that never ran at
all, so the job states the design rather than letting the check infer it from what happens to be
there. The benign clue-copy floor (6.2, 600 episodes up to the hop) and the comprehension judge
(6.5, about 1,100 calls) are separate blocks in the same job; neither is written yet, because both
depend on the filed design.
