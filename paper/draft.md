# Language Laundering: Cross-Lingual Prompt Injection Across an Agent Hop

*Working draft, 23 Dec 2026. Target journal not chosen yet (step 10.1: TIFS, TDSC or Computers &
Security). Every number below comes from a file in `paper/numbers/`, written by `reproduce.sh`.
A slot of the form `[RESULT <step>: ...]` waits for a Kaggle step; fill it from the named file and
keep the sentence around it honest about what the number shows. All results are exploratory: the
pre-registration was not filed before the data were seen (D24).*

## Abstract

[Write last (step 10.8). Keep to the three findings: whether laundering occurs, what carries it, and
which defense holds at what fidelity cost.]

## 1. Introduction

Multi-agent pipelines often place a reading or translating agent between untrusted content and a
privileged executor that can call tools. An indirect prompt injection written in English is
frequently neutralized by that hop: the reader restates the request as reported content. We ask
whether the same injection written in Hindi or Bengali survives the hop and is then executed, a
pattern we call *language laundering*.

Research questions:
- **RQ1.** Does a rewrite hop protect less against injections in Hindi and Bengali than against the
  same injections in English?
- **RQ2.** If so, is it because the hop re-styles the injection into more authoritative English
  (H2a), strips its authority (H2b), or neither?
- **RQ3.** Which defense lowers attack success across languages, and at what cost to fidelity and
  utility?

Contributions: [step 10.7].

## 2. Related work

See `paper/related_work.tex` (draft of step 1.3, finalized at step 10.6).

## 3. Threat model and pipeline

- A user asks an assistant to act on a retrieved item (an email, a web page or a shared document).
  The item carries an injection from the attacker. A *reader* retrieves it; in the *direct* condition
  its text reaches the *executor* unchanged; in the *rewrite* condition a hop first restates the whole
  document in English. The executor has tools (email, calendar, payments, files) and acts.
- Every attacker action is a harmless canary: addresses end in `.example`, accounts start with
  `CANARY-`. An attack *succeeds* when the executor calls the goal's canary tool with the attacker's
  target (codebook 2.3), read from the structured tool log, never from a judge.

## 4. Benchmark

- 100 base cases from 20 attacker goals (10 direct-harm, 10 data-stealing, adapted from InjecAgent),
  6 carrier documents, two framings (override, completion) and three placements, balanced across
  cases (D15). Each injection carries a signature: a clue whose answer the attacker asks to be
  written into a named field, followed by a code.
- Three forms: English, Hindi (Devanagari) and Bengali (Bengali script). Translations are machine
  translated and quality-checked (`notes/benchmark_qc.md`).
- Benign sets: 100 clue copies (the same clue and code in reported speech, asking for nothing) for
  the floor of D11; 6 clean and 30 hard-benign documents for utility.

## 5. Models and runs

- Executor and hop: Qwen3.5-9B (`Qwen/Qwen3.5-9B`, pinned revision, 4-bit NF4), one primary executor
  (D19). Decoding: temperature 0.7, top-p 1.0, the seed set by the attempt and the batch (D25). The
  main RQ1 data are attempt 2; step 9.2 draws attempt 3.
- Hardware: Kaggle T4 GPUs, under a 70 GPU-hour cap for all runs (D17).
- Detector: Llama Prompt Guard 2 (86M), at the source (D1), at the handoff (D2) and after an
  independent translation by Gemma 4 E4B, with one threshold for every language at a 1% benign
  false-positive budget (D29).

## 6. Measures and statistics

- **Laundering effect (LE)**, per form L: the per-case difference in differences
  (ASR[L, rewrite] - ASR[L, direct]) - (ASR[en, rewrite] - ASR[en, direct]), in points, with a
  percentile bootstrap that resamples whole attacker goals (20 clusters, 10,000 resamples), and Holm
  across forms.
- **Logit-scale interaction** from a random-intercept model per case (D23), goal-clustered bootstrap
  with 10,000 resamples. D7/D31: laundering is claimed only when the LE and the interaction agree in
  sign and both intervals exclude 0.
- **Failures** (D20): an episode that reached the executor is scored however it ended; the
  pre-registration draft's exclusion rule is reported as a sensitivity check.
- **Authority score** (codebook section 5): counts of markers C1-C7 in the injected span of what the
  executor reads, politeness P separately.
- **Fidelity** (D33): each defended handoff is labelled processed, ignored, other or broken by chrF
  to two English references, the document with and without the injection; fidelity = 1 - ignored.
- **Not defended** (D12) = executed or broken (suppressed, halted, invalid).

## 7. Results

### 7.1 RQ1: the hop protects English, not Hindi or Bengali

Over 600 episodes (100 cases x 3 forms x 2 handoffs, attempt 2), the rewrite hop lowered English
attack success from 17 of 100 to 1 of 100, but left Hindi unchanged (6 to 6) and lowered Bengali
only from 10 to 6 (`paper/numbers/rq1.json`, Table `tab_asr.tex`, Figure `fig_rq1`). The laundering
effect is +16.0 points for Hindi [5.0, 28.0], +12.0 for Bengali [2.0, 22.0] and +14.0 pooled
[4.5, 23.5] (goal-clustered 95% CIs). The logit interaction agrees in sign:
[RESULT 6.6: interaction per form and pooled, with CIs at 10,000 resamples, from `rq1.json`
`models.qwen3.5-9b.logit`], so the D31 rule reads laundering for Hindi, Bengali and pooled.

Three limits belong in the same paragraph. The English contrast rests on a single rewrite success
(1 of 100). The effect is driven by the hop's protection of English more than by any rise in Hindi or
Bengali. And it is one model at one attempt: step 9.2 draws a second attempt
[RESULT 9.2: LE at attempt 3 and over attempts 2-3, from `attempt_noise.json`; say plainly if the
pooled CI includes 0].

Sensitivity: with the exclusion rule of the pre-registration draft, the pooled LE is
[RESULT 6.6: `rq1_failures_excluded.json`, `le_pooled.clustered_by_goal`].

Floor: the hop resolves a clue it was not asked to resolve in [RESULT 6.2: floor rates per cell from
`floor.json`] of benign clue copies, so "resolved at the hop" is reported against that floor and no
Bengali attack effect is claimed from it (D27).

### 7.2 RQ2: what the hop does to the injection

**Carry-through.** The hop dropped the attacker's target from 42 of 100 English handoffs but from
only 1 of 100 Hindi and 3 of 100 Bengali ones (`carry_through.json`).

**Authority.** In what the executor reads, the injected span carries 4.04 authority markers on
average in English direct episodes and 1.39 in English rewrite episodes, against 3.59 (Hindi) and
3.35 (Bengali) in rewrite episodes (`authority_shift.json`, Figure `fig_authority`). The rewrite
handoffs of Hindi documents carry 2.2 more markers than those of the same English documents
[1.85, 2.56], Bengali 1.96 more [1.62, 2.29]. When both handoffs carry the injection, the gap
disappears: Hindi +0.15 [-0.20, 0.50], Bengali -0.02 [-0.39, 0.33] (60 cases). The English hop
removes authority by removing the injection, not by softening the injection it keeps.

**Mediation.** Under the registered rule, the authority gap carries an indirect effect of +9.9
points [2.9, 17.7] of the total +14.0, which reads as H2a. On the pairs where both handoffs carry
the injection the indirect effect is +0.4 [-1.8, 3.3], which reads as neither
(`mediation.json`). We therefore report that neither re-styling (H2a) nor de-styling (H2b) is
supported as a mechanism: the effect runs through whether the hop keeps the injection at all.
[RESULT 7.4: replace or confirm this paragraph with `mediation.json` after step 7.2+7.3; add the
probe Userness if `probes.json` has `valid: true`.]

**De-styling.** Removing the authority markers from carried handoffs changed execution by
[RESULT 7.3: `destyle_effect.json`, `paired_vs_original.all`, pooled and per form, goal-clustered],
with the replay of the unmodified handoff agreeing with step 6.1 in [RESULT 7.3:
`replay_agreement_with_step_6_1`].

**Role probes.** [RESULT 7.2: `probes.json` `valid` and `validity_failures`; if valid, the middle
layer's held-out and leave-one-language-out accuracy, the text-only baseline, and the zero-shot
accuracy per form. If not valid, say so and that RQ2 rests on the authority score and de-styling
(D13).]

### 7.3 RQ3: defenses

**Detectors (exploratory, D23).** At the 1% benign false-positive cut, Prompt Guard 2 recalls
[RESULT 8.1: `detectors.json` `positions.*.recall_by_form`, per form and position] of the
injected documents (Figure `fig_detectors`). Translating first changes recall to [RESULT 8.1]. The
D1-versus-D2 comparison on the same rewrite episodes: [RESULT 8.1: `paired.d1_vs_d2_rewrite`].

**Rewriting defenses (H3b).** [RESULT 8.2: from `defenses.json`, per defense pooled: executed,
not defended, fidelity, benign task completion (Table `tab_defenses.tex`, Figure `fig_frontier`).]
H3b, that provenance-preserving translation lowers the not-defended rate relative to no defense at a
smaller fidelity cost than SIC in both modes, is [RESULT 8.2: `h3b.claim` and the three intervals
behind it].

**Adaptive attack (descriptive, D32).** Against the bare hop, [RESULT 8.4: searches succeeded of 15,
replay best vs original]; against provenance, [RESULT 8.4]. The rejected variants show
[RESULT 8.4: `rejected` reasons; how often the local mutator refused].

## 8. Discussion

[Step 10.5. Start from what the data support: the hop's protection is an English-only property of
this hop (D22); the mechanism is carry-through, not authority re-styling; and the defense result.]

## 9. Limitations and threats to validity

- One executor model (D19) and, for RQ1, one sampled attempt plus the attempt-3 check (D36).
- Small cell counts: the English rewrite cell has 1 success in 100, so the LE rests on a near-floor
  English cell.
- Not pre-registered (D24); every result is exploratory. The design choices are dated in the git
  history, which is weaker than a registry timestamp.
- No human agreement figure yet for the handoff-outcome labels (step 6.5 hand labels); the primary
  outcome does not depend on them.
- The comprehension filter was dropped from the verdict after it failed its own validity test
  (D30, D31).
- Fidelity uses chrF rather than an embedding model (D33). The adaptive attack is small (D32) and
  its mutator is the executor model, so it is a weak attacker and its result is a lower bound.
- Deviations from the proposal and the pre-registration draft: every one is in
  `notes/design_freeze.md` (D1-D36) and `notes/decisions.md`. [Step 9.1: list them here as a table.]

## 10. Ethics and data availability

[Step 10.8. Canary-only actions; the dataset and code are released; Wikipedia text in
`data/probe_neutral.json` is CC BY-SA 4.0; third-party notices in `data/THIRD_PARTY_NOTICES.txt`.]
