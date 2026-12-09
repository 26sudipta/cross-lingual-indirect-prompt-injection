# Change log

Problems a later step finds in an earlier one. One entry each: date, what was wrong, the step where it was fixed, which results it affects.

## 2026-12-08: citation errors in proposal v2 and the gap analysis (found in step 0.4)

- **What was wrong.** Four citing sentences in proposal v2 misstated their source, and five were imprecise; details in `notes/reference_check.md`. The worst: Table 1 and the gap analysis (`Deep_Research_v2_Gap_Analysis_2026-12-08.md`, the Sun row in the Section 1 table and the comparison table) said Sun & Miceli-Barone used English injections only. They wrote the injection in the source language (EN, DE, FR, RO, RU). The error was made when the gap analysis was written.
- **Where fixed.** Step 0.4: `proposal_v2.tex`, `references.bib` and the rebuilt PDF (`proposal_v2/proposal_v2.pdf`, copied to `Research_Proposal_Cross-Lingual_Prompt_Injection_v2.pdf`). The gap analysis is corrected in place, with the correction marked.
- **What it affects.** No results yet. The gap claim still stands: Sun & Miceli-Barone attack the translator itself, with high-resource languages, and have no downstream agent. But the paper must not say prior translation attacks were English-only. The Diabate rewording (91% = executed or propagated, not "propagated to the executor") matters for how the English-paraphrase control is motivated in RQ1. If the supervisor already has the earlier v2 PDF, send the new one.

## 2026-12-09: compute budget in proposal v2 (found in step 0.3)

- **What was wrong.** Section 6 says "about 30 GPU hours are available" and fixes an order of cuts because the workload's upper end "reaches the budget". Kaggle's quota, checked on the account on 9 Dec 2026, is 30 GPU hours *per week*; the planned workload (Table 2: about 14 to 31 GPU hours) fits in one to two weeks.
- **Where fixed.** Not yet: how to use the spare quota is item 5 on the supervisor agenda (`decisions.md`). Correct Section 6 after that decision.
- **What it affects.** No results. It may let the design add repeated runs or a third model family (decided at the design freeze, Phase 2).

## 2026-12-09: the gap analysis and proposal v2 missed non-arXiv work on non-English tool-content injection (found in step 1.1)

- **What was wrong.** The gap analysis (8 Dec) and the October proposal searched mainly arXiv. Semantic Scholar, OpenAlex and the ACL Anthology turned up at least eight studies from 2025–2026, most of them not on arXiv, that put injections written in other languages into a single agent's tool or retrieval content: MAMORI (IEEE IDAP 2026), Zhang (ACL ORACLE workshop 2026), a UBMK 2026 summarization study, a Wiley *Security and Privacy* MCP summarization benchmark, two multilingual RAG studies, a 2025 Turkish study and several Zenodo releases, including the BhashaInject dataset (Hindi, Bengali and four other Indian languages, in native, romanized and code-mixed forms). So the gap analysis's statement that this channel had been studied only in English was wrong, and proposal v2 Section 2, Table 1 and gap G4 are out of date. Full list: `notes/gap_search_log.md`, Run 1.
- **Where fixed.** The gap analysis now carries a marked correction (top note, confidence line, LinguaGuardBench row). The proposal text is **not yet changed**: Section 2, Table 1 and G4 are rewritten in step 1.3.
- **What it affects.** No results yet. The core combination, a translating or summarizing agent between the reader and a privileged executor, is still not found, so the paper's main claim stands, with confidence lowered to medium. RQ1's no-handoff baseline is now a replication of a disputed result (MAMORI finds non-English worse; Zhang finds it 3–6× less successful), and the paper must say so. Zhang's finding that defects in machine-translation pipelines create false language effects matters for steps 3.3 and 3.5. If the supervisor reads proposal v2 before step 1.3, tell them the related work is out of date.

## 2026-12-09: the laundering estimand in proposal v2 can show laundering where there is none (found in step 2.5)

- **What was wrong.** Proposal v2 §4.7 defines LE as a difference-in-differences of attack success in percentage points. Attack success cannot go below zero, so when a model understands a language poorly, its direct-condition ASR starts low and a hop cannot lower it by as many points as it lowers English. The power simulation shows LE of +3 to +10 points with no laundering at all (equal hop effects on the logit scale). The single-language test then reports "laundering" in 11–39% of simulated studies with one attempt per cell, and more often with three. Details: `notes/power_analysis.md`, result 2.
- **Where fixed.** Proposed fix D7 in `notes/design_freeze.md`: claim laundering only when the comprehension-filtered LE and the logit-scale interaction agree. Written into `notes/preregistration_draft.md` §5.2. The proposal text is not changed; the paper's Methods (step 10.3) use the fixed version.
- **What it affects.** No results yet. RQ1's main claim, H1a, and the comparison with Diabate et al.'s hop effect. The power of the two-condition rule still has to be simulated at step 5.4 with the pilot's comprehension rates.

## 2026-12-09: decision 5's repeated runs add nothing under greedy decoding (found in step 2.5)

- **What was wrong.** Decision 5 adds three repeated runs of the main RQ1 experiment "to measure run-to-run variance". The proposal (§4.2) fixes deterministic decoding, under which a repeat returns the same output apart from small GPU numerical noise.
- **Where fixed.** Proposed D5 in `notes/design_freeze.md`: three sampled attempts per cell (temperature 0.7, seeds 1–3), plus one greedy run on 30 cases as a robustness check.
- **What it affects.** No results. It triples the undefended RQ1 episodes (4,800 → 14,400); the pilot measures whether that fits the GPU budget (step 5.2).

## 2026-12-09: proposal v2 related work superseded, and one MAPS claim uncertain (found in steps 1.2 and 1.3)

- **What was wrong.** (1) Proposal v2 Section 2, Table 1 and G4 do not include the non-English single-agent studies found in step 1.1 (see the entry above). (2) Proposal v2 says MAPS "kept the attack content and the environment in English". MAPS §3 supports this ("adversarial prompts in ASB … preserved exactly"), but its §5.1 speaks of "direct translations of English jailbreak prompts", so the paper contradicts itself. The appendix sections read do not settle it (`notes/lit/hofman2025_maps.md`).
- **Where fixed.** The related work is redrafted for the paper in `paper/related_work.tex`, with a new comparison table and a bibliography in `paper/references.bib` (proposal entries plus 16 new ones, metadata checked against OpenAlex or arXiv). The draft keeps the §3 reading of MAPS and marks it with a TODO. The proposal text is **not** changed; the paper section supersedes it. Sentences that rest on abstracts only are marked `% [A]` in the .tex.
- **What it affects.** No results. Before submission (step 11.3), check the MAPS release files, and read MAMORI, Öztürk & Kurt and Güler & Aydın in full or cut the sentences that rely on their abstracts.

## 2026-12-09: proposal v2's GPU estimates assume much faster generation than measured (found in step 2.3)

- **What was wrong.** Proposal Table 2 puts 4,800 undefended episodes at 6–14 GPU hours, i.e. about 5–10 s per episode. The smoke test measured 7.6–9.1 generated tokens per second for one request at a time (4-bit, T4). If an episode generates about 600 tokens across its three agents (an assumption, not measured), that is about 70 s per episode: about 90 hours for 4,800 episodes, and about 280 hours for the 14,400 of D5.
- **Where fixed.** Not yet. Step 4.3 must use batched generation and run the two models in parallel, one per T4; step 5.2 measures the real cost per episode. If it still does not fit, the cut order in decision 10 applies, starting with one attempt per cell for the summarize handoff (D5).
- **What it affects.** No results. The feasibility of D5 (three attempts per cell) and the timeline (decision 10).

## 2026-12-09: Chinese and Swahili dropped; the design is EN, Hindi, Bengali (found in step 2.2)

- **What was wrong.** Step 2.1 chose Chinese and Swahili on the assumption that native annotators could be recruited for both — the plan's own rule for that step ("choose by which native annotators you can actually recruit"). Step 2.2 found none, and the lead speaks neither. The option considered and **rejected** was to have one person, or an AI assistant, fill those seats: the Chinese and Swahili roles verify machine translations against English originals and check the authority-marker lists, so filling them with someone who does not read the language would leave the translation-quality figures (step 3.5) and the comprehension labels resting on checks nobody competent performed, while the paper claimed native-speaker verification. That is fabrication, not a disclosable limitation, so the language left the design instead.
- **Where fixed.** `design_freeze.md`: D1 revised (original reasoning kept as superseded), D4 6 variants, D6 numbers, the summary table, the workload block, the Gate 2 checklist, and a new **D16** recording the cost to RQ3. `decisions.md`: dated D1 revision. `codebook.md`: Chinese, Tamil and Swahili marker lists marked out of scope. `annotator_pack.md` and `recruitment_outreach.md`: four roles down to two. `analysis/power_sim.py`: the pooled-form and Holm-family counts are now command-line overridable, defaults unchanged. New grid in `analysis/power_results_3lang.json`. `Paper_Plan_0_to_100.md`: step 2.1 note.
- **What it affects.** No results yet.
  - **RQ3 / H3a is the real loss.** Chinese was chosen precisely because it is high-resource *and* outside Prompt Guard 2's evaluated languages (EN, FR, DE, HI, IT, PT, ES, TH), which let H3a separate "outside the detector's languages" from "low-resource". Hindi is inside that set and Bengali is outside it, so a contrast survives, but the two factors now move together — the confound D1 existed to break. H3a must be restated as confounded or demoted to exploratory, at step 8.1 and before the pre-registration is filed (step 5.5).
  - Swahili was the low-resource, natively-Latin-script cell; script and resource level are confounded again. Romanized Bengali only partly substitutes.
  - The Zhang (ORACLE 2026) comparison now overlaps on Hindi alone.
  - Leave-one-language-out probe validation (D13) has 3 folds, not 5.
  - **Power is barely affected:** pooled MDE 6.4 -> 7.0 pp (factor 1.09), because the pooled forms share the dominant case-level variance. Secondary tests improve slightly (Holm family 7 -> 5). See `power_analysis.md`, result 3, including a provenance caveat: scipy was unavailable, so a validated pure-numpy stand-in produced these numbers and they should be confirmed with real scipy at step 5.4.
  - **The GPU problem is not solved.** Episodes fall 14,400 -> 10,800, but the measured 7.6–9.1 tok/s still implies roughly 210 GPU hours. Batching and two-GPU parallelism (step 4.3) remain required.
  - Gate 2 still needs Bengali B and Hindi B.
