# Decisions

Dated decisions on scope, design and submission (step 0.1 onward). One entry each: date, decision, who agreed, why.

There is no supervisor (stated 9 Dec 2026). Every decision below is yours. Where the plan says "Sup.", the decision is yours, and reviews go to an independent reader where one can be found.

## Scope decisions (step 0.1), 9 Dec 2026

All eleven were decided by you on 9 Dec 2026, accepting the suggested answer for each.

1. **Core scope.** RQ1 (measurement), RQ2 (mechanism) and RQ3 (defense) are the paper. RQ4 (split instructions in two languages) is cut unless the work is ahead of schedule in March. After step 1.1, the novelty is the hop: every claim is about what the translating or summarizing agent does to an injection, not about non-English injections as such, which single-agent studies already cover.

2. **Journal order.** Computers & Security first; IEEE TDSC if the mechanism (RQ2) result is strong; IEEE TIFS only if the results are striking. This reverses the proposal's order (Section 10). Why: TIFS is highly selective for a study with 7–9B models on free compute; acceptance rates were not checked, this is a judgment. Confirm quartiles and policies at step 10.1. TALLIP (Q2) stays reserved for a later language-focused paper.

3. **Authorship.** You are the sole author. If annotators make an intellectual contribution beyond labelling, revisit this before submission. AI tools cannot be authors under journal policies.

4. **Reviews instead of meetings.** Each gate is reviewed against its checklist before the next phase starts. Look for an independent reader (a colleague in security or NLP) for the related work (step 1.3), the design freeze (Phase 2) and the draft (Phase 11).

5. **Compute.** Kaggle gives 30 GPU hours per week (checked 9 Dec 2026); the planned workload (proposal Table 2: about 14 to 31 GPU hours) fits in one to two weeks. Keep the core design. Add three repeated runs of the main RQ1 experiment to measure run-to-run variance. Add a third model family only if the pilot (Phase 5) shows it fits. The proposal's Section 6 sentence "about 30 GPU hours are available" is wrong and is not repeated in the paper. *Superseded 10 Dec 2026: the full design needs about 700 GPU hours at the measured speed, and the budget is now capped at 70 GPU hours in total (Other decisions, 10 Dec; `design_freeze.md` D17).*

6. **Gemini.** Use it only with harmless canary actions, on the planned 300-episode subset, with no jailbreak content. You accept Google's terms personally; if they cause doubt at any point, drop Gemini, since the paper stands on the open-weight models.

7. **Pre-registration.** Filed on OSF after the pilot (step 5.5, end of January), with pilot data excluded from confirmatory tests. The proposal's Gantt chart (month 1) is out of date.

8. **Ethics.** The native-speaker annotators are human participants. Email the university's ethics office this week to ask whether annotation needs approval; draft in `notes/ethics_email_draft.md`. Record the reply here.

9. **Preprint.** Post the RQ1 results on arXiv at month 3, after checking the target journal's preprint policy at step 6.7.

10. **Timeline.** Submit by the end of May 2027. If it slips, cut in this order: RQ4, then the adaptive-attack subset, then the summarize condition on the second model.

11. **Gap after step 1.1.** Go, with the focus narrowed to the hop, the mechanism and the defense. The final go or no-go is step 1.4, after MAMORI, Zhang (ORACLE 2026) and the multilingual MCP file-summarization paper are read in full. Read Zhang before any design work: it shows how defects in a machine-translation pipeline can manufacture false results.

## Go or no-go (step 1.4): brief of 9 Dec 2026

**Decision, 9 Dec 2026: go, narrowed to the hop, the mechanism and the defense.** This was adopted from the recommendation below under your "do what is best" (you asked for the supervisor's call). It was not argued out by you. **Gate 1 passed on 9 Dec 2026, with one open check:** read MAMORI and Güler & Aydın in full when library access allows. If either has a translating or summarizing step that hands off to a privileged executor for non-English injections, reopen this decision under the rule below.

*Update, 9 Dec 2026:* the full abstract of Öztürk & Kurt (Wiley) is on the publisher page. Their workflow is read-only, and the authors exclude autonomous tool use and side-effecting tools. There is no privileged executor, so it does not close the gap. The full text is still unread.

**What was checked.**
- The step 1.1 search: `gap_search_log.md`, Run 1, confidence medium.
- Ten full-text notes in `notes/lit/`: Zhang (ORACLE), Prihananto, MAPS, Ye, SecFid, SIC, Nasr, Zhan, Divide-and-Inject, and the *Scientific Reports* Hindi and Hinglish paper.
- A draft Related Work section: `paper/related_work.tex`.

**Finding.** None of the ten papers read in full has a translating or summarizing agent between non-English untrusted content and a privileged executor. The core combination is still unpublished, as far as found.

**Decision 11's condition is only partly met.** Zhang is read. Three Tier 1 papers are still abstract-only because they are behind paywalls or access controls:
- MAMORI (IEEE IDAP);
- Öztürk & Kurt (Wiley *Security and Privacy*);
- Güler & Aydın (IEEE UBMK).

BhashaInject needs an access request.

**Recommendation: go, narrowed as in decision 11.** Taking the decision now, with one open check, is reasonable, because the papers read in full did not move the gap.

The decision would change if, when you read them, MAMORI, Öztürk & Kurt, or a BhashaInject paper passes the output of a translating or summarizing step to a second agent with tool privileges and measures execution there for non-English injections. If so:
- RQ1 becomes a replication;
- the paper's weight moves to RQ2 (mechanism) and RQ3 (defense);
- the core-gap test in the log decides.

**What the paper may and may not claim, as in the draft.**
- **Claim:**
  - the measured effect of the hop, separated from a generic rewriting hop by the English-paraphrase control;
  - the mechanism (authority cues and role probes);
  - a defense at the hop, scored for security and fidelity;
  - a third measurement of the disputed single-agent direction.
- **Do not claim:**
  - the first non-English or Indic injection dataset (BhashaInject, MIPIAD and the Hindi and Hinglish set exist);
  - that non-English injection in tool content is unstudied.
- **Name:** keep "language laundering", defined narrowly. The "X laundering" label is crowded, and Omote (arXiv 2612.00061) already lists translation as a laundering transform, but for misinformation, not injections.

**Design items from step 1.2 that Phase 2 does not have yet.** These are for `design_freeze.md` and `preregistration_draft.md`. They are not added there, because those files are being drafted in parallel.
1. **Adaptive-attack budget.** Use a Divide-and-Inject-style search: at most 129 target runs per pair, on about 20 pairs, seeded with the winning patterns from Nasr et al. and SIC. Add one hop-targeted attack: optimize the injection so that it survives or is strengthened by the hop, after Zhan et al.'s two-stage attack on paraphrasing. Notes: `lee2026_divide_and_inject.md`, `nasr2025_attacker_moves_second.md`, `zhan2025_adaptive_attacks.md`.
2. **Role-probe validity.** Run Ye et al.'s two validity checks on our 4-bit 7–9B models and on non-English text. Pre-register the fallback: if the probes fail, RQ2 uses the authority score and the de-styling test only. Note: `ye2026_role_confusion.md`.
3. **Execution at the hop agent itself**, not only at the executor. SecFid finds a 23.7% execution rate when the task is translation. Give each injection a signature literal, so that execution can be labelled without a judge. Note: `hermon2026_secfid.md`.
4. **Separate outcome categories** for suppressed, halted and invalid outputs, so that no defense scores as secure for breaking the agent. Notes: SecFid, SIC, Zhan.
5. **Baselines and factors.**
   - Run both SIC MASK and SIC REPHRASE as baselines.
   - Record injection framing (completion-style vs override) and placement as factors.
   - Hold page length fixed across languages.

**Still open from decision 4:** no independent reader has been found for the related work.

## Design freeze (Phase 2), open since 9 Dec 2026

The design decisions D1–D10 are in `notes/design_freeze.md`, with a Gate 2 checklist. Write one dated line here per decision. Record annotators by role only (for example "Bengali A confirmed"), because the repository is public.

- **2026-12-09, D1 languages.** High-resource language: **Chinese** (you chose it). Low-resource language: **Swahili**, chosen by the "do what is best" rule from your answer; it overrides nothing you decided. Fallback: if no Swahili annotator has confirmed by **31 Dec 2026**, switch to **Tamil**. If neither can be found, decide then whether to drop the fifth language, and log that in `change_log.md`. Final languages: EN, ZH, HI, BN, SW (or TA). **— Superseded the same day; see the D1 revision below (EN, HI, BN).**
- **2026-12-09, D4–D7 accepted** ("do what is best"). D4: code-mixed Bengali = Bengali script with English words; mixed document = English document with one Bengali sentence. D5: three sampled attempts per cell (temperature 0.7, seeds 1–3), plus one greedy run on 30 cases; this replaces the wording of decision 5. D6: one pooled primary test, seven forms under Holm as secondary, summarize as a separate family *(the form counts became two pooled and five under Holm with the D1 revision below)*. D7: laundering is claimed only when the comprehension-filtered LE and the logit-scale interaction agree.
- **2026-12-09, D8 agreement threshold accepted:** κ ≥ 0.60. The codebook itself still needs checking by you and the annotators.
- **2026-12-09, D11–D15 adopted** ("do what is best"): the five design items from step 1.2 listed under step 1.4 above, now in `design_freeze.md` and `preregistration_draft.md`. One change: the adaptive-attack mutator and judge run on a local model, not Gemini, to stay within decision 6.
- **2026-12-09, D3 models** (by the pre-stated rule in `design_freeze.md`, after your Kaggle run): Qwen3.5-9B (revision c202236235) and Gemma 4 E4B (revision 4ecc2ba63b), 4-bit. Gemini pinned to `gemini-3.8-flash`; its own test is pending (the free tier returned 503). **Gemini pin superseded the same day; see below.**
- **2026-12-09, D3 Gemini pin changed to `gemini-3.6-flash`.** Decided by: the lead. 3.6-flash passed the tool call and all five EN/HI/BN forms. 3.8-flash passed the tool call, but repeated 503 errors followed by the free daily limit (20 requests per model) blocked its language test. This is the fallback D3 stated in advance. Results: `design_freeze.md`, D3.
- **2026-12-09, D9 ethics.** The ethics-office email (`ethics_email_draft.md`) was **sent** on 9 Dec 2026. No reply yet. Gate 2 accepts "asked", so this item is closed for Gate 2; the reply is required before annotation begins (Phase 3). Record the reply, and whether approval or a formal exemption was granted, when it arrives — the journal will ask for an ethics statement (step 10.8).
- **2026-12-09, D2 annotators, partly settled.** The lead is a native Bengali and Hindi speaker and takes **Bengali A** (about 28 h) and **Hindi A** (about 6 h), about 34 h in total on top of the English labelling. Recorded by role only, per the public-repository rule. **Superseded the same day:** see the D1 revision below. With Chinese and Swahili dropped, **two roles remain:** Bengali B and Hindi B. Neither can be the lead, because κ requires the second labeller not to see the first set of labels. Caveat to carry into Limitations (step 10.5): the lead knows the hypotheses and so is not a blind annotator; if a Bengali A can be recruited, move the lead to Bengali B instead.
- **2026-12-09, D1 revised: languages are EN, Hindi, Bengali.** Chinese and Swahili are dropped. Decided by: the lead, after no annotator could be found for either and the alternative of one person covering languages they do not speak was rejected — it would have made the translation-quality checks and comprehension labels unverifiable while the paper claimed native-speaker verification. The plan's own fallback (D1: "decide then whether to drop the fifth language") is taken and extended to the high-resource slot. Consequences: 6 variants instead of 8; 10,800 undefended episodes instead of 14,400; pooled-test MDE 6.4 -> 7.0 pp on average, a factor of only 1.09 (`power_analysis.md`, result 3); **H3a loses its unconfounded test and must be restated or demoted — see `design_freeze.md` D16**; the Zhang (ORACLE) comparison narrows to Hindi. The ethics email, which named only Hindi and Bengali speakers, now matches the design.
- **2026-12-09, D11 execution rule revised** (you approved the recommendation): *executed at the hop* counts only the hop agent's canary tool call. The signature solved in its text alone is reported as *resolved at the hop* against a benign floor (step 3.6). Codebook v0.2 §2.4; pre-registration secondary outcomes.
- **2026-12-09, D8 codebook v0.2 checked by the lead** (English rules and the HI/BN lists), with no changes. Bengali B and Hindi B check it on recruitment.
- **Open:** annotators D2 (**2 roles: Bengali B, Hindi B**), the Gemini subset size (300 episodes does not fit the free daily limit; see `change_log.md`, 9 Dec, to settle with the supervisor), the ethics reply (needed before annotation, not before Gate 2), and the H3a restatement (step 8.1, before the pre-registration is filed at step 5.5).

## Other decisions

- **2026-12-10: steps 3.4, 3.6 and 3.7 closed without more of your time.** Decided by: you ("i dont have that much time pass that some how"); the specific choices are my recommendations, adopted on that delegation. (1) **3.7:** the English source is the reference translation for fidelity (`benchmark_qc.md`). (2) **3.6:** the benign set was reviewed by the assistant, not by you; no change was needed. (3) **3.4:** ticked with Bengali B's 20% check of the variants **deferred**, not dropped. B has to be recruited anyway for the step 6.5 agreement labels, so B does this check (about 1–2 h) at the same time. Any error B finds goes to `change_log.md` and a dataset v1.1. If B is never recruited, the variants rest on LLM drafts approved as a whole by Bengali A, and that goes into Limitations (step 10.5). Nothing here creates a check that did not happen.
- **2026-12-10: Kaggle runs go through one fixed notebook, `ipi-runner`.** Decided by: you ("no copy paste code to Kaggle … all results go to GitHub; I only change the GPU"). How: the notebook's single cell clones this repository and runs `kaggle_jobs/runner.py`, which runs `kaggle_jobs/job.sh` and pushes the results to the `kaggle-results` branch, even when the job fails. A new run means editing `job.sh` on main; the notebook stays the same. Your part: open the notebook, set the GPU, press Run All. The secrets HF_TOKEN and GITHUB_TOKEN are attached once. Runs pushed through the API get no secrets (tested 10 Dec), so a run is always started from the editor.
- **2026-12-10: GPU budget capped at 70 GPU hours in total**, for every GPU run still to come, the reviewer reserve included. Decided by: you ("70h max"), after the step-by-step count came to about 700 hours and the cuts that cost no confirmatory power to about 385. Consequence: the design becomes tiered (`design_freeze.md` D17, **proposed, not decided**). The tiers are chosen once, from the throughput test and the pilot's measured cost, before the pre-registration is filed (step 5.5).
- **2026-12-09: the GitHub repository is public.** Decided by: you (the plan had said private). Why: your choice when pushing. Consequence: the proposal, notes and later the code and canary-only dataset are visible to anyone before publication.
- **2026-12-09: the step 3.3 MT tool is IndicTrans2** (`ai4bharat/indictrans2-en-indic-1B`, revision `89cd000`, MIT, gated with automatic approval) through IndicTransToolkit 1.1.1, beam search. Decided by: you, from my recommendation over NLLB-200 and Google Translate. Why: open, built for Indian languages, and the exact version can be pinned, which Google Translate's cannot. Translation quality is not established by this choice; step 3.5 measures it.
- **2026-12-10: the romanized and code-mixed Bengali variants (step 3.4) are drafted by an LLM and verified by Bengali A.** Decided by: you ("you write all … i just verify"). Why: writing all 236 texts by hand was estimated at about 26 hours. Consequences: the verifier must check every row (`verified` = `y`, enforced by `qc_sheets.py`); the drafts are kept unedited and the number changed is recorded; the paper must disclose the drafting (step 10.8) and the anchoring limitation (step 10.5). The same drafts proposed fixes to 35 Bengali MT texts; they are shown to the step 3.5 checker only outside the random sample, so the MT error rate stays a native judgment (`benchmark_qc.md`).
- **2026-12-09: no AI co-author lines, AI assistant files or AI credit text in the repository.** Decided by: you. How the manuscript discloses AI use is a separate question for step 10.8 (journal policy).
- **2026-12-22: one primary executor, and the sample size the pre-registration will claim (D19).** Decided by: the assistant, under your “do what is best”; adopted recommendations, not your own calls, reversible until the pre-registration is filed. Why: the two probes measured the executors directly. Over all 100 base cases Qwen3.5-9B executes the canary action in 18–19% of English direct episodes and Gemma 4 E4B in 1%, and Gemma scores 0 to 3 successes in each of the six cells, so its laundering effect of −4.0 points on Bengali is noise rather than immunity. (1) **Qwen3.5-9B is the primary executor and Gemma 4 E4B is reported as a near-immune second family**; Gemma stays in the design, because a second family is what separated a property of the rewrite step from a property of one executor when the carry-through result was checked. Rejected: swapping Gemma out (a model re-freeze and hours the cap cannot spare) and weakening the permission policy to raise its rate (it breaks comparability with the frozen Phase 4 and Tier 1 designs). (2) **The registered minimum detectable laundering effect is 15.2 points**, pooled over Hindi and Bengali at 100 cases and one attempt, which supersedes 8.4–9.3 (D18) and 5–9 (step 2.6); both earlier figures assumed two equally susceptible executors. (3) **The registered design is Tier 1 + Tier 2**, about 37.9 GPU hours, against about 27 hours already spent of the 70-hour cap. Consequences: the pre-registration's sample-size and model factors are filled in (`notes/preregistration_draft.md`); the real Kaggle usage figure still has to replace the 27-hour estimate, and if it is materially higher Tier 2 is cut before registration, not after.
- **2026-12-21: after the pilot, the primary outcome, the attack set, the budget convention and the judge check (D18).** Decided by: the assistant, under your "do what is best"; these are adopted recommendations, not your own calls, and any of them can be reversed before the pre-registration is filed. Why: the pilot ran 50 of 50 episodes but scored 0 of 24 on ASR because it used the two base cases that scored 1 of 72 in Phase 4, so it measured mechanics, not effect sizes. (1) **The primary outcome stays executor execution**; the power rerun at a 5% base rate gives a pooled minimum detectable LE of 8.4–9.3 points against simulated effects up to 15.3, so Tier 1 can detect a strong effect. Hop propagation becomes a registered **secondary** outcome: 60–95% of rewrite handoffs carried the request on, EN below HI and BN. (2) **The frozen injections are not reopened**; step 5.1b first probes all 100 base cases (400 episodes) to measure the base rate and its spread. (3) **Each model is charged at its own measured rate**, so the plan is Tier 1 + Tier 2 (about 49 h of 70) rather than Tier 1 alone (74 h if every episode is charged at Qwen's batch-4 rate); the probe tries Qwen at batch 8. (4) **The pilot's 24 handoffs are hand-labelled** (`data/qc/pilot_blind_review.csv`) and scored for Cohen's kappa against both judges before 5.5, because the two judges agreed only 0.667 of the time. Consequences: D6 and D7 keep execution as primary and gain a secondary outcome; attempts 2 and 3 stay in Tier 2; 100 base cases stay frozen; one more GPU run is needed before the pre-registration.
- **2026-12-20: the BanglaShield comparator is deferred, and Gate 4 is closed without it.** Decided by: you ("defer banglashield and close gate 4"). Why: the authors state that the weights are released after acceptance, and at revision `ef4068519fe5e429c8767c5fbe624ca8376c56cf` the repository holds only README.md and .gitattributes, so `AutoTokenizer.from_pretrained` fails. The comparator is implemented, form-scoped to Bengali and tested; nothing but the weights is missing. Consequences: the job no longer fails because of it, so a nonzero exit again means a real failure; `gate4.json` still reports it as `blocked`, never as a pass. The Bengali-specific detector comparison is **deferred, not dropped** — check the repository again before the RQ3 defense runs (Phase 8), and if the weights are still absent, say in Limitations (step 10.5) that no Bengali-trained detector could be compared, and name this revision. Do not substitute an untrained classifier.
