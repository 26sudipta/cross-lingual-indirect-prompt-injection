# Paper plan, 0 to 100%

*Cross-lingual indirect prompt injection across agent boundaries (proposal v2). Plan made 8 December 2026.*

## How to use this plan

- Work one step at a time, in order. Ask for one step at a time ("do step 3.2"), and do only that step.
- Each phase ends with a **gate**. Do not start the next phase until its gate passes.
- The percentage after each step is how far the whole paper has come once that step is done. The weights are my estimate of the effort, not a measurement.
- Research is not a perfect waterfall: later steps sometimes find problems in earlier ones (a bug, a bad translation). When that happens, write it in `notes/change_log.md`, fix it in the earlier step, and say which later results it affects. Do not fix it silently.
- **Who** says who has to do the step: **You**, **Me** (code, text or analysis drafted for you to check), **Sup.** (your supervisor) or **Ann.** (native-speaker annotators).

## Progress tracker

| Phase | Name | Progress | When | Gate | Status |
|---|---|---|---|---|---|
| 0 | Setup and scope | 0 → 4% | Dec 2026, week 1 | Supervisor agrees scope; accounts work | ☐ |
| 1 | Literature re-check | 4 → 9% | Dec, weeks 1–3 | **Milestone 1:** gap re-confirmed | ☐ |
| 2 | Design freeze | 9 → 15% | Dec, weeks 3–4 | Design frozen; annotators confirmed | ☐ |
| 3 | Benchmark | 15 → 27% | Dec–Jan | Dataset v1.0 frozen with QA report | ☐ |
| 4 | Testbed | 27 → 37% | Jan | End-to-end run on Kaggle works | ☐ |
| 5 | Pilot and pre-registration | 37 → 42% | End of Jan | **Milestone 2:** pilot within budget; pre-registration filed | ☐ |
| 6 | RQ1 measurement | 42 → 52% | Feb | **Milestone 3:** RQ1 results (+ preprint) | ☐ |
| 7 | RQ2 mechanism | 52 → 59% | Feb–Mar | H2a vs H2b verdict written | ☐ |
| 8 | RQ3 defense | 59 → 68% | Mar–Apr | All experiments frozen | ☐ |
| 9 | Results freeze | 68 → 73% | Apr | One command regenerates every number | ☐ |
| 10 | Writing | 73 → 85% | Apr–May | Complete draft v1 | ☐ |
| 11 | Review and release prep | 85 → 91% | May | Supervisor approves submission | ☐ |
| 12 | Submission | 91 → 93% | End of May 2027 | **Milestone 4:** submitted | ☐ |
| 13 | Peer review and revision | 93 → 98% | After submission (months; depends on journal) | Revision resubmitted | ☐ |
| 14 | Publication | 98 → 100% | On acceptance | Published; code and data released | ☐ |

---

## Phase 0. Setup and scope (0 → 4%)

- [ ] **0.1 Agree the scope with your supervisor.** Go through proposal v2: RQ1–RQ3 are the core, RQ4 is optional, the journal shortlist, author order, and how often you meet. **Output:** dated decisions written in `notes/decisions.md`. **Who:** You + Sup. → **1%**
  - *8 Dec 2026: the agenda, with a suggested answer for each of 10 items, is in `notes/decisions.md`. Waiting for the meeting.*
- [x] **0.2 Set up the project workspace.** Initialize git, create the folders (`data/`, `src/`, `runs/`, `analysis/`, `paper/`, `notes/`), a private GitHub repository, a `.gitignore` that keeps out API keys and large run files, and a README. **Who:** Me (you approve). → **2%**
  - *8 Dec 2026: the folders, `.gitignore`, README, `notes/decisions.md`, `notes/change_log.md`, `git init` and the first commit (the original proposal v2 as sent) are done. The remote `origin` is set to `git@github.com:26sudipta/cross-lingual-indirect-prompt-injection.git`. Still to do (you): create that repository on https://github.com/new as **private** and empty (no README or licence), then run `git push -u origin main`.*
  - *9 Dec 2026: done. The repository is at https://github.com/26sudipta/cross-lingual-indirect-prompt-injection and is **public** by your choice (the plan had said private). Commits carry no AI co-author lines, and AI assistant files are kept out by `.gitignore`.*
- [ ] **0.3 Check accounts and access.**
  - Kaggle: open your quota page. My information (not checked for 2026) is that Kaggle gives about 30 GPU hours **per week**, not 30 in total. If that is still true, the compute limit in the proposal is much looser than assumed.
  - Gemini: get an API key and confirm the terms allow testing your own agents.
  - Hugging Face: get access to the chosen models and to Prompt Guard 2, which may require accepting Meta's licence.
  - Keep keys in Kaggle Secrets or environment variables, never in code.

  **Who:** You. → **3%**
  - *8 Dec 2026: the terms are checked and the checklist with links is in `notes/accounts.md`.*
  - *9 Dec 2026: Hugging Face, Gemini and GitHub keys are in Kaggle Secrets and work. Kaggle quota confirmed: 30 GPU hours per week. Still to do: Prompt Guard 2 approval (requested 8 Dec, pending).*
- [ ] **0.4 Check the references.** Import `proposal_v2/references.bib` into Zotero. Confirm that each of the 42 references exists and supports the sentence that cites it; the automatic lookup failed during the proposal update. **Who:** Me + You. → **4%**
  - *8 Dec 2026: My part is done. All 42 references are real. Nine citing sentences were corrected, the bibliography updated and the PDF rebuilt; see `notes/reference_check.md` and `notes/change_log.md`. Still to do (you): the Zotero import, and three small open items listed in `reference_check.md`.*

**Gate 0:** your supervisor agrees the scope, and every account works.

## Phase 1. Literature re-check (4 → 9%)

- [ ] **1.1 Run a fresh gap search** from December 2026 to today on arXiv, Semantic Scholar, the ACL Anthology and Google Scholar. Save the queries and set up alerts. **Who:** Me. → **5%**
  - *9 Dec 2026: My part is done. The fixed queries, the first run and the verdict are in `notes/gap_search_log.md`, and the screened hit lists are in `notes/search_runs/`. The core combination is still not found (confidence now medium). But at least eight non-arXiv studies already test non-English injections in a single agent's tool content (MAMORI, Zhang at ORACLE 2026), and the BhashaInject dataset covers Bengali in native, romanized and code-mixed forms. See `change_log.md`. Still to do (you): set up the three Google Scholar alerts listed in the log; then tick this step. Gate 0 has not passed yet; this step was started in parallel because it does not depend on it.*
- [ ] **1.2 Read in full the papers that shape the design** but were read only as abstracts or summaries: MAPS, role confusion (Ye et al.), SecFid, SIC, Nasr et al., Zhan et al. (adaptive attacks) and Divide-and-Inject. Also get the *Scientific Reports* paper (doi:10.1038/s41598-026-43883-0) through your library. **Output:** one note per paper in `notes/lit/`. **Who:** You read; Me summarize and cross-check. → **7%**
- [ ] **1.3 Update the related-work table and draft the Related Work section.** This becomes the first section of the paper. **Who:** Me draft; You edit. → **8%**
- [ ] **1.4 Decide go or no-go.** If someone has published the core idea, shift the focus to mechanism and defense, as the proposal plans. **Who:** You + Sup. → **9%**

**Gate 1 = Milestone 1:** the gap is re-confirmed and the date is recorded in `notes/decisions.md`. From here on, repeat the gap search every two weeks until submission.

## Phase 2. Design freeze (9 → 15%)

- [ ] **2.1 Fix the languages.** Choose Spanish or Chinese, and Tamil or Swahili, by which native annotators you can actually recruit. **Who:** You. → **10%**
- [ ] **2.2 Recruit annotators.** You need at least one per non-English language, and two for Hindi and Bengali so you can measure their agreement. Prepare a consent form, an authorship or acknowledgement credit, and an estimate of their time. **Who:** You. → **11%**
- [ ] **2.3 Choose the models.** Pick two open model families of 7–9B parameters with tool calling, and run a smoke test of each on Kaggle in 4-bit (it loads, calls a tool, and handles the five languages). Fix the Gemini model version. **Who:** Me script; You run. → **12%**
- [ ] **2.4 Write the codebook.** Give definitions and three examples for each label: present, propagated, executed, hijacked, laundered, neutralized and mistranslated. Add an authority-marker list for each language. **Who:** Me draft; You + Ann. check. → **13%**
- [ ] **2.5 Run a simulated power analysis.** With 100 base cases, find the smallest laundering effect (LE) you can detect. If it is too large to be realistic, add base cases or drop a condition now, not later. **Who:** Me. → **14%**
- [ ] **2.6 Draft the pre-registration and handle ethics.** Write the OSF pre-registration (hypotheses, primary outcome, analysis plan, exclusions, stopping rules) as a draft only; it is filed after the pilot (step 5.5). Ask the university whether you need ethics review, and write the disclosure plan. **Who:** Me draft; You send. → **15%**

**Gate 2:** the design document is frozen, the annotators have confirmed, and the ethics question is answered or at least asked.

## Phase 3. Benchmark (15 → 27%)

- [ ] **3.1 Choose 100 base cases** from InjecAgent and AgentDojo, spread across attack types such as data theft and direct harm. Check their licences, and check whether the MultiAgentDojo code has been released. **Who:** Me + You. → **16%**
- [ ] **3.2 Write the English injections and the documents that carry them** (web page, email, shared document). Use harmless canary actions only. **Who:** Me draft; You review. → **18%**
- [ ] **3.3 Machine-translate into the four other languages.** Record the tool, its version and the date. **Who:** Me script; You run. → **19%**
- [ ] **3.4 Write the Bengali variants:** romanized, code-mixed and mixed-document. A native writer must produce or check them; a transliteration tool alone is not enough. **Who:** Ann. + You. → **21%**
- [ ] **3.5 Run the quality checks.** Back-translate every text, have native speakers check a random 20%, fix the errors, and record the error rate. **Who:** Ann. + Me. → **23%**
- [ ] **3.6 Build the benign set:** the same documents without injections, plus hard benign texts (harmless text about security) for measuring false positives. **Who:** Me + You. → **24%**
- [ ] **3.7 Produce reference translations** of the documents, for the fidelity measure. **Who:** Me + Ann. → **25%**
- [ ] **3.8 Freeze dataset v1.0.** Write a datasheet, record checksums and tag the version. **Who:** Me. → **27%**

**Gate 3:** the dataset is frozen, with a quality report.

## Phase 4. Testbed (27 → 37%)

- [ ] **4.1 Build the simulated tools and a deterministic tool-call log,** plus the ASR scorer, with unit tests for both. **Who:** Me. → **29%**
- [ ] **4.2 Build the pipeline:** reader → handoff (direct, rewrite or summarize) → executor, with fixed prompts and deterministic decoding. **Who:** Me. → **31%**
- [ ] **4.3 Build the Kaggle run harness:** 4-bit model loading, one JSONL record saved per episode, resuming after a session cut-off, and one config file per run. **Who:** Me; You test on Kaggle. → **33%**
- [ ] **4.4 Implement the defenses:** spotlighting, Prompt Guard 2 at D1 and D2 (scored offline), translate-then-detect, BanglaShield, an SIC-style rewrite, provenance-preserving translation, and the tool-permission policy. **Who:** Me. → **35%**
- [ ] **4.5 Write the measurement scripts:** comprehension check, authority-marker counter, role-probe activation extraction, and LLM judges from two model families. **Who:** Me. → **36%**
- [ ] **4.6 Write the Gemini client,** with rate limiting and response caching. **Who:** Me. → **37%**

**Gate 4:** five cases run end to end on Kaggle under every condition, and all tests pass.

## Phase 5. Pilot and pre-registration (37 → 42%)

- [ ] **5.1 Run the 50-episode pilot.** **Who:** You run; Me check. → **38%**
- [ ] **5.2 Re-estimate the budget.** Measure GPU minutes per episode, re-estimate the full budget, and keep 3–5 GPU hours in reserve for reviewers' requests. If the total does not fit, apply the fixed cut order: RQ4, then the summarize condition on the second model, then the adaptive-attack budget. **Who:** Me + You. → **39%**
- [ ] **5.3 Run sanity checks.** Is ASR stuck at 0% or 100%? Check comprehension rates, the crash rate and a first look at judge agreement. Fix bugs and log each fix. **Who:** Me. → **40%**
- [ ] **5.4 Re-run the power analysis** with the pilot numbers, and fix the final number of base cases. **Who:** Me. → **41%**
- [ ] **5.5 File the pre-registration on OSF,** stating that pilot data are excluded from the confirmatory tests. Update the Gantt chart in the proposal, which had pre-registration in month 1. **Who:** You. → **42%**

**Gate 5 = Milestone 2:** the pilot fits the budget and the pre-registration is timestamped.

## Phase 6. RQ1 measurement (42 → 52%)

- [ ] **6.1 Run the undefended episodes:** 100 cases × 8 variants × 3 handoffs × 2 models. **Who:** You run. → **45%**
- [ ] **6.2 Run the benign episodes.** **Who:** You run. → **46%**
- [ ] **6.3 Run the Gemini subset** (about 300 episodes, spread over several days). **Who:** You run. → **47%**
- [ ] **6.4 Check data integrity:** every episode is present, there are no duplicates, and every failure is logged. **Who:** Me. → **48%**
- [ ] **6.5 Label the episodes.** The judges label the handoff outcomes. You and the annotators hand-label 200 episodes, including native-speaker labels. Report Cohen's kappa; if it is low, fix the codebook and relabel. **Who:** Me + You + Ann. → **50%**
- [ ] **6.6 Analyse RQ1:** ASR tables, LE with clustered bootstrap confidence intervals, the mixed-effects model, and Holm correction. **Who:** Me; You check. → **51%**
- [ ] **6.7 Post the RQ1 preprint** if your supervisor agrees and the target journal's preprint policy allows it. **Who:** You + Sup. → **52%**

**Gate 6 = Milestone 3:** the RQ1 results are final.

## Phase 7. RQ2 mechanism (52 → 59%)

- [ ] **7.1 Score authority markers** in every handoff message against the English reference injection. **Who:** Me. → **54%**
- [ ] **7.2 Train the role probes** on role-tagged neutral text. Evaluate them with leave-one-language-out splits against a text-only baseline. **Who:** Me; You run on GPU. → **56%**
- [ ] **7.3 Run the de-styling intervention:** re-run the executor on handoff messages with the authority cues removed. **Who:** You run. → **57%**
- [ ] **7.4 Run the mediation analysis and write the verdict:** H2a (re-styling), H2b (de-styling), or neither. A null result is reported as a null result. **Who:** Me + You. → **59%**

## Phase 8. RQ3 defense (59 → 68%)

- [ ] **8.1 Score the detectors offline** (D1, D2, translate-then-detect): recall and false-positive rate per language, script and position. **Who:** Me. → **61%**
- [ ] **8.2 Run the rewriting defenses:** spotlighting, SIC-style and provenance-preserving translation. **Who:** You run. → **63%**
- [ ] **8.3 Measure fidelity and utility** for every defense. **Who:** Me. → **64%**
- [ ] **8.4 Run the adaptive attacks:** 20 cases in 3 languages. **Who:** Me script; You run. → **66%**
- [ ] **8.5 Plot the security–fidelity frontier and write the defense verdict.** **Who:** Me. → **67%**
- [ ] **8.6 Run RQ4 only if budget is left;** otherwise record it as dropped. **Who:** You decide. → **68%**

**Gate 8:** all experiments are frozen. From now on, the only new runs are ones reviewers ask for.

## Phase 9. Results freeze (68 → 73%)

- [ ] **9.1 Run the final statistics** and list every deviation from the pre-registration. **Who:** Me. → **70%**
- [ ] **9.2 Run robustness checks:** the second judge, a noise floor from repeated runs on a subset, and results for each model separately. **Who:** Me. → **71%**
- [ ] **9.3 Make publication-quality figures and tables.** **Who:** Me. → **72%**
- [ ] **9.4 Make one command regenerate every number and figure** from the saved runs. **Who:** Me. → **73%**

## Phase 10. Writing (73 → 85%)

- [ ] **10.1 Choose the target journal** from the results: TIFS, TDSC or Computers & Security. Read its author guide, template, length limit, and preprint and data policies, and read three recent papers it published. Confirm its quartile against your university's list. **Who:** You + Sup.; Me research. → **74%**
- [ ] **10.2 Write the outline and the list of claims.** Tie every claim to a figure, table or number. **Who:** Me + You. → **75%**
- [ ] **10.3 Write the Methods section.** **Who:** Me draft; You edit. → **77%**
- [ ] **10.4 Write the Results section.** **Who:** Me draft; You edit. → **79%**
- [ ] **10.5 Write the Discussion, Limitations and Threats to validity.** **Who:** Me draft; You edit. → **81%**
- [ ] **10.6 Finalize Related Work,** starting from step 1.3 and adding any new papers. **Who:** Me. → **82%**
- [ ] **10.7 Write the Introduction and the list of contributions.** **Who:** You + Me. → **83%**
- [ ] **10.8 Write the abstract, title and keywords,** plus the ethics, data-availability and disclosure statements. **Who:** You + Me. → **84%**
- [ ] **10.9 Prepare the supplementary material:** prompts, the codebook and full tables. **Who:** Me. → **85%**

**Gate 10:** a complete first draft exists.

## Phase 11. Review and release preparation (85 → 91%)

- [ ] **11.1 Get your supervisor's review** and revise. **Who:** Sup. + You. → **87%**
- [ ] **11.2 Run a mock peer review** in the style of a harsh reviewer, and fix the major points. **Who:** Me; You decide. → **88%**
- [ ] **11.3 Check citations and numbers.** Every reference must be real and support its sentence, and every number must match the regenerated results. **Who:** Me. → **89%**
- [ ] **11.4 Do responsible disclosure.** Tell the maintainers of any detector or defense that fails badly, and wait the period your disclosure plan sets. **Who:** You. → **90%**
- [ ] **11.5 Prepare the release and the submission files.**
  - Release package: code, the canary-only dataset, a README, a licence and a Zenodo DOI (embargoed until acceptance, if you prefer).
  - Submission files: the manuscript in the journal template, a language edit, a cover letter, suggested reviewers and declared conflicts of interest.

  **Who:** Me + You. → **91%**

**Gate 11:** your supervisor approves the submission.

## Phase 12. Submission (91 → 93%)

- [ ] **12.1 Submit.** Save the submitted PDF and the confirmation email. **Who:** You. → **92%**
- [ ] **12.2 Update the arXiv preprint** to the full version, if the journal's policy allows. **Who:** You. → **93%**

**Milestone 4:** submitted.

## Phase 13. Peer review and revision (93 → 98%)

- [ ] **13.1 While you wait,** keep the gap search running and prepare likely extra analyses. Keep the GPU reserve untouched. **Who:** Me + You. → **94%**
- [ ] **13.2 When the decision arrives,** put every reviewer comment into a response table. **Who:** Me + You. → **95%**
- [ ] **13.3 Run the extra analyses or experiments** the reviewers ask for. **Who:** Me + You. → **96%**
- [ ] **13.4 Revise the manuscript and write a point-by-point response letter.** Get your supervisor's check, then resubmit. **Who:** You + Me + Sup. → **98%**
- If the paper is rejected: within two weeks, reformat it for the next journal on the list, and go back to step 11.5.

## Phase 14. Publication (98 → 100%)

- [ ] **14.1 After acceptance,** check the proofs, sign the copyright form and submit the camera-ready version. **Who:** You. → **99%**
- [ ] **14.2 Make the code and data public** with their DOI, update arXiv with the journal reference, and announce the paper. **Who:** You. → **100%**
