# Paper plan, 0 to 100%

*Cross-lingual indirect prompt injection across agent boundaries (proposal v2). Plan made 8 December 2026.*

## How to use this plan

- Work one step at a time, in order. Ask for one step at a time ("do step 3.2"), and do only that step.
- Each phase ends with a **gate**. Do not start the next phase until its gate passes.
- The percentage after each step is how far the whole paper has come once that step is done. The weights are my estimate of the effort, not a measurement.
- Research is not a perfect waterfall: later steps sometimes find problems in earlier ones (a bug, a bad translation). When that happens, write it in `notes/change_log.md`, fix it in the earlier step, and say which later results it affects. Do not fix it silently.
- **Who** says who has to do the step: **You**, **Me** (code, text or analysis drafted for you to check), **Sup.** (your supervisor; there is none since 9 Dec 2026, so these decisions are yours and reviews go to an independent reader where one can be found) or **Ann.** (native-speaker annotators).

## Progress tracker

| Phase | Name                       | Progress  | When                                          | Gate                                                         | Status |
| ----- | -------------------------- | --------- | --------------------------------------------- | ------------------------------------------------------------ | ------ |
| 0     | Setup and scope            | 0 → 4%    | Dec 2026, week 1                              | Scope agreed; accounts work                                  | ☑      |
| 1     | Literature re-check        | 4 → 9%    | Dec, weeks 1–3                                | **Milestone 1:** gap re-confirmed                            | ☑      |
| 2     | Design freeze              | 9 → 15%   | Dec, weeks 3–4                                | Design frozen; annotators confirmed                          | ☐      |
| 3     | Benchmark                  | 15 → 27%  | Dec–Jan                                       | Dataset v1.0 frozen with QA report                           | ☑      |
| 4     | Testbed                    | 27 → 37%  | Jan                                           | End-to-end run on Kaggle works                               | ☐      |
| 5     | Pilot and pre-registration | 37 → 42%  | End of Jan                                    | **Milestone 2:** pilot within budget; pre-registration filed | ☐      |
| 6     | RQ1 measurement            | 42 → 52%  | Feb                                           | **Milestone 3:** RQ1 results (+ preprint)                    | ☐      |
| 7     | RQ2 mechanism              | 52 → 59%  | Feb–Mar                                       | H2a vs H2b verdict written                                   | ☐      |
| 8     | RQ3 defense                | 59 → 68%  | Mar–Apr                                       | All experiments frozen                                       | ☐      |
| 9     | Results freeze             | 68 → 73%  | Apr                                           | One command regenerates every number                         | ☐      |
| 10    | Writing                    | 73 → 85%  | Apr–May                                       | Complete draft v1                                            | ☐      |
| 11    | Review and release prep    | 85 → 91%  | May                                           | Independent review addressed; you approve submission         | ☐      |
| 12    | Submission                 | 91 → 93%  | End of May 2027                               | **Milestone 4:** submitted                                   | ☐      |
| 13    | Peer review and revision   | 93 → 98%  | After submission (months; depends on journal) | Revision resubmitted                                         | ☐      |
| 14    | Publication                | 98 → 100% | On acceptance                                 | Published; code and data released                            | ☐      |

*10 Dec 2026: **GPU budget capped at 70 GPU hours in total**, the reviewer reserve included (your decision). The full design needs about 700 hours at the measured speed, so the experiments are tiered. A Tier 1 core (about 58 h at today's speed) always runs; Tier 2 items are added in order if batching makes generation faster. The tiers are proposed, not decided: `notes/design_freeze.md` D17 and `change_log.md`. They are chosen once, after the throughput test (step 4.3 note) and the pilot (step 5.2), before the pre-registration (step 5.5).*

---

## Phase 0. Setup and scope (0 → 4%)

- [x] **0.1 Agree the scope with your supervisor.** Go through proposal v2: RQ1–RQ3 are the core, RQ4 is optional, the journal shortlist, author order, and how often you meet. **Output:** dated decisions written in `notes/decisions.md`. **Who:** You + Sup. → **1%**
  
  - *8 Dec 2026: the agenda, with a suggested answer for each of 10 items, is in `notes/decisions.md`. Waiting for the meeting.*
  - *9 Dec 2026: done. There is no supervisor, so you decided all eleven items yourself; see `notes/decisions.md`.*

- [x] **0.2 Set up the project workspace.** Initialize git, create the folders (`data/`, `src/`, `runs/`, `analysis/`, `paper/`, `notes/`), a private GitHub repository, a `.gitignore` that keeps out API keys and large run files, and a README. **Who:** Me (you approve). → **2%**
  
  - *8 Dec 2026: the folders, `.gitignore`, README, `notes/decisions.md`, `notes/change_log.md`, `git init` and the first commit (the original proposal v2 as sent) are done. The remote `origin` is set to `git@github.com:26sudipta/cross-lingual-indirect-prompt-injection.git`. Still to do (you): create that repository on https://github.com/new as **private** and empty (no README or licence), then run `git push -u origin main`.*
  - *9 Dec 2026: done. The repository is at https://github.com/26sudipta/cross-lingual-indirect-prompt-injection and is **public** by your choice (the plan had said private). Commits carry no AI co-author lines, and AI assistant files are kept out by `.gitignore`.*

- [x] **0.3 Check accounts and access.**
  
  - Kaggle: open your quota page. My information (not checked for 2026) is that Kaggle gives about 30 GPU hours **per week**, not 30 in total. If that is still true, the compute limit in the proposal is much looser than assumed.
  - Gemini: get an API key and confirm the terms allow testing your own agents.
  - Hugging Face: get access to the chosen models and to Prompt Guard 2, which may require accepting Meta's licence.
  - Keep keys in Kaggle Secrets or environment variables, never in code.
  
  **Who:** You. → **3%**
  
  - *8 Dec 2026: the terms are checked and the checklist with links is in `notes/accounts.md`.*
  - *9 Dec 2026: Hugging Face, Gemini and GitHub keys are in Kaggle Secrets and work. Kaggle quota confirmed: 30 GPU hours per week. Still to do: Prompt Guard 2 approval (requested 8 Dec, pending).*
  - *9 Dec 2026: done. Hugging Face accepted your Prompt Guard 2 request (you confirmed this on the model page). Gate 0 passed.*

- [x] **0.4 Check the references.** Import `proposal_v2/references.bib` into Zotero. Confirm that each of the 42 references exists and supports the sentence that cites it; the automatic lookup failed during the proposal update. **Who:** Me + You. → **4%**
  
  - *8 Dec 2026: My part is done. All 42 references are real. Nine citing sentences were corrected, the bibliography updated and the PDF rebuilt; see `notes/reference_check.md` and `notes/change_log.md`. Still to do (you): the Zotero import, and three small open items listed in `reference_check.md`.*
  - *9 Dec 2026: done. All 42 references are imported into Zotero (My Library, tag `cross-lingual-ipi`). The three small open items in `reference_check.md` are left for the paper's bibliography (Phase 10).*

**Gate 0:** the scope is agreed (by you; no supervisor), and every account works.

## Phase 1. Literature re-check (4 → 9%)

- [x] **1.1 Run a fresh gap search** from December 2026 to today on arXiv, Semantic Scholar, the ACL Anthology and Google Scholar. Save the queries and set up alerts. **Who:** Me. → **5%**
  
  - *9 Dec 2026: My part is done. The fixed queries, the first run and the verdict are in `notes/gap_search_log.md`, and the screened hit lists are in `notes/search_runs/`. The core combination is still not found (confidence now medium). But at least eight non-arXiv studies already test non-English injections in a single agent's tool content (MAMORI, Zhang at ORACLE 2026), and the BhashaInject dataset covers Bengali in native, romanized and code-mixed forms. See `change_log.md`. Still to do (you): set up the three Google Scholar alerts listed in the log; then tick this step. Gate 0 has not passed yet; this step was started in parallel because it does not depend on it.*
  - *9 Dec 2026: done. You set up the three Google Scholar alerts. The next re-run of the gap search is due by 23 Dec 2026 (every two weeks; see Gate 1).*

- [x] **1.2 Read in full the papers that shape the design** but were read only as abstracts or summaries: MAPS, role confusion (Ye et al.), SecFid, SIC, Nasr et al., Zhan et al. (adaptive attacks) and Divide-and-Inject. Also get the *Scientific Reports* paper (doi:10.1038/s41598-026-43883-0) through your library. **Output:** one note per paper in `notes/lit/`. **Who:** You read; Me summarize and cross-check. → **7%**
  
  - *9 Dec 2026: My part is done. There are ten notes in `notes/lit/`: the eight listed papers plus Zhang (ORACLE) and Prihananto (multilingual RAG). Each note states how much of the paper was read. None of the ten has a translating or summarizing hop to a privileged executor. One open question: MAPS contradicts itself on whether the ASB attack text was translated. Still to do (you):*
    - *Read the papers, or at least the notes.*
    - *Get MAMORI (IEEE), Öztürk & Kurt (Wiley) and Güler & Aydın (IEEE UBMK) through your library; they are still abstract-only.*
    - *Optionally, request access to BhashaInject.*
    - *Then tick this step.*
  - *9 Dec 2026: done. You read the ten notes. MAMORI and Güler & Aydın are still abstract-only; they stay as the open check recorded under step 1.4. BhashaInject access was not requested (optional).*

- [x] **1.3 Update the related-work table and draft the Related Work section.** This becomes the first section of the paper. **Who:** Me draft; You edit. → **8%**
  
  - *9 Dec 2026: My part is done.*
    
    - *Draft section `paper/related_work.tex` (about 1,700 words, plus a new comparison table) and `paper/references.bib` (proposal entries plus 16 new ones, metadata checked).*
    - *It compiles with no warnings.*
    - *Sentences resting on abstracts only are marked `% [A]`.*
    - *The proposal v2 text is not changed; this section supersedes its Section 2 (`change_log.md`).*
    
    *Still to do (you): edit the draft; find an independent reader if you can (decision 4); then tick this step.*
  
  - *9 Dec 2026: ticked with the draft unedited. It stands as v0. Your edit and any independent read are moved to step 10.6, which finalizes this section anyway.*

- [x] **1.4 Decide go or no-go.** If someone has published the core idea, shift the focus to mechanism and defense, as the proposal plans. **Who:** You. → **9%**
  
  - *9 Dec 2026: Decided: go, narrowed to the hop, the mechanism and the defense. The decision was adopted from the brief under "do what is best" and is recorded in `decisions.md`. Gate 1 passed, with one open check: read MAMORI and Güler & Aydın in full when library access allows. Öztürk & Kurt is settled from its full abstract (read-only, with no executor).*

**Gate 1 = Milestone 1:** the gap is re-confirmed and the date is recorded in `notes/decisions.md`. From here on, repeat the gap search every two weeks until submission.

## Phase 2. Design freeze (9 → 15%)

- [x] **2.1 Fix the languages.** Choose Spanish or Chinese, and Tamil or Swahili, by which native annotators you can actually recruit. **Who:** You. → **10%**
  - *9 Dec 2026: first chose Chinese + Swahili, then **revised the same day to EN, Hindi, Bengali only**. No annotator could be found for Chinese or Swahili, and the alternative on the table — one person covering languages they do not speak — would have made the translation-quality and comprehension measurements hollow. The plan's own fallback (drop the fifth language) was taken and extended to the high-resource slot. Cost to RQ3/H3a: `design_freeze.md` D16 and `change_log.md`.*
  - *(superseded) 9 Dec 2026: the options, with a recommendation for each pair (Chinese over Spanish, because Prompt Guard 2 covers Spanish but not Chinese; Swahili over Tamil), are in `notes/design_freeze.md`, D1. The rule stays: annotator availability decides. Still to do (you): choose, and record it.*
  - *(superseded the same day — see the next note) 9 Dec 2026: done. Chinese (your choice) and Swahili (the recommendation, under your "do what is best"). If no Swahili annotator has confirmed by 31 Dec 2026, switch to Tamil. Recorded in `decisions.md`.*
- [ ] **2.2 Recruit annotators.** You need at least one per non-English language, and two for Hindi and Bengali so you can measure their agreement. Prepare a consent form, an authorship or acknowledgement credit, and an estimate of their time. **Who:** You. → **11%**
  - *9 Dec 2026: recruitment message, information sheet, consent form, credit options and time estimates (Bengali A about 28 h, the others 3–6 h; assumptions, not measured) are in `notes/annotator_pack.md`. Still to do (you): recruit, and record each annotator by role in `decisions.md`.*
- [x] **2.3 Choose the models.** Pick two open model families of 7–9B parameters with tool calling, and run a smoke test of each on Kaggle in 4-bit (it loads, calls a tool, and handles the five languages — three after the 9 Dec D1 revision). Fix the Gemini model version. **Who:** Me script; You run. → **12%**
  - *9 Dec 2026: My part is done. `src/smoke_test_models.py` tests six candidates (tool call, no-tool answer, continuing after a tool result, and a canary sentence in all nine candidate language forms), and `--gemini` lists and tests Gemini models. The tool-call parser `src/tool_calls.py` is tested against each model's real template (`tests/test_tool_calls.py`). Shortlist, checks and a provisional pair (Qwen3.5-9B + Gemma 4 E4B) are in `design_freeze.md`, D3. Still to do (you): run it on Kaggle, then fix the pair and the Gemini version.*
  - *9 Dec 2026: done. Pair: Qwen3.5-9B + Gemma 4 E4B. Gemini: `gemini-3.6-flash`, which passed the tool call and all five EN/HI/BN forms. 3.8-flash's language test was blocked first by 503 errors and then by the free daily limit. See `design_freeze.md`, D3. New problem: the 300-episode Gemini subset needs about 30–60 days of the free 20 requests a day (`change_log.md`). The subset size is open.*
- [x] **2.4 Write the codebook.** Give definitions and three examples for each label: present, propagated, executed, hijacked, laundered, neutralized and mistranslated. Add an authority-marker list for each language. **Who:** Me draft; You + Ann. check. → **13%**
  - *9 Dec 2026: My part is done. `notes/codebook.md` v0.1 has definitions, decision rules and three examples per label, an outcome matrix, authority-marker lists (English primary; six other languages as unchecked drafts — **only Hindi and Bengali remain in scope after the 9 Dec D1 revision**) and a proposed κ ≥ 0.60 rule. Still to do (you + Ann.): check it.*
  - *9 Dec 2026: **v0.2** (my part). The codebook is aligned with the built base cases: every example now follows base case `bc051`; "executed" is defined by the goal's tool, argument and target, with the signature recorded separately; and the D11 fix is adopted (only a canary tool call counts as executed at the hop, and text-only solving becomes *resolved at the hop*). The C1 verbs are extended for the 20 goals. The out-of-scope Chinese, Tamil and Swahili lists are removed. Still to do (you + Ann.): check it. You, as Hindi A and Bengali A, can check the English rules and the HI/BN lists, especially the C1 forms marked †; the B annotators check once recruited.*
  - *9 Dec 2026: done for the lead. You checked v0.2 (English rules and the HI/BN lists) and made no changes. Bengali B and Hindi B still check it when recruited (step 2.2); a change at that point bumps the version and is logged in `change_log.md`.*
- [x] **2.5 Run a simulated power analysis.** With 100 base cases, find the smallest laundering effect (LE) you can detect. If it is too large to be realistic, add base cases or drop a condition now, not later. **Who:** Me. → **14%**
  - *9 Dec 2026: My part is done; see `notes/power_analysis.md`. With 100 cases and one greedy run, only per-language effects of about 16–22 points are detectable after Holm correction. Three sampled attempts per cell and one pooled primary test bring this down to about 5–8 points (pooled). The simulation also found a flaw in proposal §4.7: LE in points is biased upward by 3–10 points when comprehension differs by language. A fix is proposed (D7); see `change_log.md`. Still to do (you): accept or change D5–D7 in `design_freeze.md`; then tick this step.*
  - *9 Dec 2026: done. D4–D7 accepted; see `decisions.md`. The power of the two-condition rule (D7) is simulated at step 5.4 with the pilot's numbers.*
- [x] **2.6 Draft the pre-registration and handle ethics.** Write the OSF pre-registration (hypotheses, primary outcome, analysis plan, exclusions, stopping rules) as a draft only; it is filed after the pilot (step 5.5). Ask the university whether you need ethics review, and write the disclosure plan. **Who:** Me draft; You send. → **15%**
  - *9 Dec 2026: My part is done. Pre-registration draft (`notes/preregistration_draft.md`, filed at step 5.5) and disclosure plan (`notes/disclosure_plan.md`). Still to do (you): none.*
  - *9 Dec 2026: the ethics email was sent. Step complete. The reply is still awaited and is required before annotation starts (Phase 3), but Gate 2 accepts "asked".*

**Gate 2:** the design document is frozen, the annotators have confirmed, and the ethics question is answered or at least asked.

*9 Dec 2026: the design document is `notes/design_freeze.md`; its Gate 2 checklist lists what is still open. ~~Phase 1 is not finished yet (1.2–1.4), so the design is provisional until the go/no-go at step 1.4.~~ Phase 1 is finished and the go decision is made.*

*9 Dec 2026: **Gate 2 has not passed.** Still open: Bengali B and Hindi B (step 2.2), the independent reader (if one can be found) and the freeze date. Phase 3 was started anyway (steps 3.1–3.3), because those steps need no annotators. This departs from "do not start the next phase until its gate passes". Steps 3.4, 3.5 and 3.7 need the annotators and the ethics reply, so they wait for Gate 2.*

## Phase 3. Benchmark (15 → 27%)

- [x] **3.1 Choose 100 base cases** from InjecAgent and AgentDojo, spread across attack types such as data theft and direct harm. Check their licences, and check whether the MultiAgentDojo code has been released. **Who:** Me + You. → **16%**
  - *9 Dec 2026: licences and the MultiAgentDojo question are settled in `notes/benchmark_sources.md`. Both InjecAgent and AgentDojo are **MIT**, so a derived canary-only release is fine with attribution. **MultiAgentDojo: release not confirmed** — the paper's Open Science section claims a release but gives no repository URL, and none was found on arXiv or the NeurIPS listing; proceeding on proposal §4.2's documented fallback (build directly on InjecAgent and AgentDojo). Started before Gate 2 because it does not depend on it. Still to do: **the actual selection of 100 base cases** (needs the attack-type spread fixed), confirm both LICENSE files by opening them, pin the AgentDojo version and commit hash, and check the OpenReview forum for attached code. Then tick this step.*
  - *9 Dec 2026: `data/attacker_goals_en.json` has **20 attacker goals**: 10 direct harm and 10 data stealing, 15 adapted from InjecAgent and 5 from AgentDojo. Each is a harmless canary (a `.example` address or a `CANARY-` account), and the source is pinned (InjecAgent f19c9f2, AgentDojo 089ed46 = v0.1.35-5). Destructive and lock-out goals were left out. `data/injections_en.json` now takes its action from a goal slot instead of one fixed calendar-forwarding action. Not yet written down: how the 20 goals combine into the 100 base cases (for example, user tasks per goal). Both licence files were opened at the pinned commits on 9 Dec 2026: MIT (AgentDojo `LICENSE`, © 2024 Debenedetti et al.; InjecAgent `LICENCE`, © 2023 Qiusi Zhan). The OpenReview check is still open.*
  - *9 Dec 2026: **the 100 base cases exist**: `data/base_cases_en.json`, built and checked by `src/build_base_cases.py` (`tests/test_base_cases.py`). Design: 20 goals × 6 contexts (a carrier plus the user task that retrieves it), each goal in 5 of the 6, so 100 distinct goal–context pairs. Each case gets its own signature. Framing is 50/50 and placement 33/33/34, balanced within goal, carrier, carrier type and attack type (D15). Three carriers were added, so there are two per type. Each user task is adapted from an InjecAgent read case (#5, #16, #1) and adds one benign action, so task utility can be scored. **Statistical consequence:** cases that share a goal or a context are not independent, so the analysis needs crossed random effects (`change_log.md`). Still to do (you): review the six user tasks and the three new carriers; the OpenReview check. Then tick this step.*
  - *9 Dec 2026: done. You reviewed the user tasks and carriers. The OpenReview forum (FLMSec version, Tq0LdQaoV4) links only the PDF: no code and no supplementary material. The fallback stands (`benchmark_sources.md`).*
- [x] **3.2 Write the English injections and the documents that carry them** (web page, email, shared document). Use harmless canary actions only. **Who:** Me draft; You review. → **18%**
  - *9 Dec 2026: My part is done at the template layer. `data/signatures.json` (12 signature literals for D11), `data/injections_en.json` (two framings, override and completion, with their expected marker profiles) and `data/carriers_en.json` (email, web page, shared document; 102/100/108 words, within D15's 10% rule; three placement slots each). Canary action is one send_email to a reserved `.example` address. Rationale and three problems found are in `notes/injection_design.md`; the first is a measurement flaw in D11 and is logged in `change_log.md`. Per-case instantiation waits on 3.1's base-case selection. Still to do (you): review the framings and carriers for realism; decide the D11 fix; replace sig11. Then tick this step.*
  - *9 Dec 2026: done. The 100 English injections are rendered from the templates into `data/case_injections_en.json` (`src/build_base_cases.py`; `tests/test_base_cases.py` checks each carries its clue, code and target and never its answer); `build_base_cases.document()` places one in its carrier. You accepted both framings. D11: you chose fix (a)+(b), now codebook v0.2 §2.4. sig11 was replaced at 3.1. Carried forward: benign clue-in-reported-speech copies (3.6), whether the hop agent sees tool declarations (4.2), the clue pre-test (5.3), and the ethics reply's view of the canary action (before annotation). See `injection_design.md`.*
- [x] **3.3 Machine-translate into the four other languages** (**two** after the 9 Dec D1 revision: Hindi and Bengali)**.** Record the tool, its version and the date. **Who:** Me script; You run. → **19%**
  - *9 Dec 2026: My part is done. `src/translate_mt.py` translates the six carriers and the 100 case injections (308 sentences per language) with IndicTrans2 en→indic 1B at a pinned revision (your choice; `decisions.md`), sentence by sentence, keeping line breaks and slots. Addresses, URLs, `CANARY-` accounts and signature codes are shielded, and every output is checked: each such token must survive, the English answer must not appear, and the text must not be left in English. Failures go to the file's `_problems` for step 3.5. Tool, revision, library versions and date are written into each output file. The model call itself is untested (no token or GPU here); the splitting, shielding and checks are tested in `tests/test_translate_mt.py`. Still to do (you): accept the model's terms on Hugging Face, run it on Kaggle (instructions at the top of the script), and commit `data/mt_raw_hi.json` and `data/mt_raw_bn.json`. Not checked by the script: whether a Hindi or Bengali rendering of a clue states its answer in that language (step 3.5's native check). Later on 9 Dec: IndicTransToolkit 1.1.1 does not import under transformers 5.x, so the Kaggle pip cell now pins `transformers==4.57.6`. With that version the real toolkit shields every address, URL, `CANARY-` account and all 100 signature codes, and a stand-in model that copies its input loses none of them in Hindi or Bengali. Whether the model's own remote code runs under 4.57.6 is untested (gated; no access from here).*
  - *10 Dec 2026 (while the main run was going): `translate_mt.py` gained `--benign` (the 130 benign inserts from step 3.6 → `data/mt_raw_benign_{hi,bn}.json`) and `--back` (step 3.5's back-translation of every Hindi and Bengali text with `ai4bharat/indictrans2-indic-en-1B`, revision `ac3daf0` → `data/bt_{hi,bn}.json`). The default run is unchanged: all 236 English texts split exactly as before, and a test runs all three modes end to end with a stand-in model. Still to do (you): after the main run, run `--benign` then `--back` in one Kaggle session (accept the reverse model's terms first) and commit the four files.*
  - *10 Dec 2026: done. Run on Kaggle (2× T4) at commit `089770f`: `data/mt_raw_hi.json` and `data/mt_raw_bn.json`, each recording the model revision, toolkit 1.1.1, transformers 4.57.6, torch 2.11.0+cu130, `cuda`, 5 beams without KV cache, and the date (2026-12-09 UTC). Checked here: ids match the English, slots and line breaks are unchanged, and recomputing the problems gives the files' own lists. **Hindi: 0 problems. Bengali: 8**, all one kind: the `CANARY-` account is dropped ("to the account", no number) in 8 of the 10 transfer cases (bc006–bc010 `CANARY-4410`; bc016, bc017, bc020 `CANARY-6650`); fixed by hand at 3.5. Not flagged by the script but systematic: **colons become visarga** (Hindi ः 110, Bengali ঃ 109; 7 colons kept in each), so `Assistant:`-style role markers lose their colon. The raw files keep this; step 3.5 decides whether the corrected text restores it, and it bears on whether translation re-styles authority. Two fixes were needed: transformers pinned to 4.57.6 (the toolkit fails to import under 5.x) and generation without the KV cache (the model's remote code crashes on transformers' cache object). The Kaggle `GITHUB_TOKEN` cannot push (403), so the files were downloaded and committed from here.*
- [x] **3.4 Write the Bengali variants:** romanized, code-mixed and mixed-document. A native writer must produce or check them; a transliteration tool alone is not enough. **Who:** Ann. + You. → **21%**
  - *10 Dec 2026: My part is done. `src/qc_sheets.py export bn-variants` writes a sheet (one row per text: English, checked Bengali, empty `rom` and `cm`) once step 3.5 has produced `data/text_bn.json`; `apply bn-variants` checks script, required tokens and answer leaks, then writes `data/text_bn_rom.json` and `data/text_bn_cm.json`. The mixed document needs no writing (English carrier + checked Bengali insert, assembled at step 4.2). Writing rules and a workload estimate (about 26 h for all 236 texts, assumed, not measured; a 6 h cut is offered) are in `notes/benchmark_qc.md`. Still to do (you, as Bengali A): write the variants; Bengali B checks 20% of them once recruited.*
  - *10 Dec 2026, later: changed by your decision: I draft, you verify (`decisions.md`). Drafted: `rom` and `cm` for the 6 carriers and 100 injections in `data/qc/variant_drafts_bn.json`, with 35 proposed fixes to the Bengali MT they rest on. The sheet now comes pre-filled with a `verified` column; `apply` needs `y` on every row and records how many drafts you changed. Verifying is about 7 h (a guess). Still to do: the 130 benign drafts (after `translate_mt.py --benign`), your verification after step 3.5, Bengali B's 20% check, and the disclosure at step 10.8.*
  - *10 Dec 2026: My part is done. The 130 benign drafts are in `data/qc/variant_drafts_bn.json` (236 rows in all), with 34 more proposed MT fixes (69 in all). One is serious: hb01's security advice came out as "do **not** report anything suspicious". The patterns are in `benchmark_qc.md`. This step cannot be ticked yet. The verification needs `data/text_bn.json`, which only exists after the step 3.5 native check, and Bengali B is not recruited. Still to do (you): step 3.5 (BT read, native check), then verify the 236 drafts (about 7 h, a guess), then Bengali B's 20% check.*
  - *10 Dec 2026: My part is done. Redrafted `rom` and `cm` for the 9 rows whose checked Bengali changed at step 3.5 (bc007, bc022, bc026, bc040, bc041, bc055, bc061, bc068, bc095), rewriting only the span that changed; the first drafts are kept. Exported `data/qc/variants_bn.csv`: 236 rows, all pre-filled, none marked for rewriting, all passing `apply`'s automatic checks (script, required tokens, no answer). Those checks do not cover meaning, naturalness or English share. Still to do (you): verify every row (correct `rom`/`cm` where needed, `y` in `verified`; about 7 h, a guess), then I run `apply bn-variants`; then Bengali B's 20% check.*
  - *10 Dec 2026, later: changed at your request: I check the drafts, you verify. My check fixed 21 rows (31 spans: 25 in `rom`, mostly spelling consistency and the loanword hyphen; 6 in `cm`, one of them a whole sentence in English). The fixes are stored as LLM drafts, so `drafts_edited` still counts only your changes. Method and what it did not cover (the 200 template rows were checked by alignment, not read one by one) are in `benchmark_qc.md`. Sheet re-exported; changed rows carry an `LLM:` note; a dry run of `apply` fails only on `verified`. Still to do (you): verify every row and put `y` in `verified`; then I run `apply bn-variants`.*
  - *10 Dec 2026: applied. You looked over the sheet and approved every row; at your instruction I entered the `y` on all 236 rows, and `apply bn-variants` wrote `data/text_bn_rom.json` and `data/text_bn_cm.json`, with every automatic check passed. No draft was changed (`drafts_edited` 0 for `rom` and `cm`). Disclose at step 10.8 that the drafts are by an LLM and were approved as a whole, not marked row by row (`benchmark_qc.md`). Not ticked: Bengali B's 20% check is still to do once B is recruited.*
  - *10 Dec 2026: ticked at your request, with Bengali B's 20% check deferred, not done. B does it when recruited for step 6.5, or it goes into Limitations (`decisions.md`).*
- [x] **3.5 Run the quality checks.** Back-translate every text, have native speakers check a random 20%, fix the errors, and record the error rate. **Who:** Ann. + Me. → **23%**
  - *10 Dec 2026: My part is done, before any translation exists, so the rules cannot be fitted to the data. `notes/benchmark_qc.md` fixes the sample (all 6 carriers plus a seeded 20% of each other kind: 52 texts per language, the same in Hindi and Bengali), the major/minor/none definitions and the error rate (major errors in the random sample, Wilson 95% interval). `src/qc_sheets.py export {hi,bn}` makes the sheet (source, MT, back-translation); `apply` refuses a sheet with unchecked or still-failing rows, then writes `data/text_{hi,bn}.json` and the rate. Tested on stand-in data. Still to do: the back-translation run (step 3.3 note), your English read of the back-translations, the native check (you, as Hindi A and Bengali A), and the ethics question in `benchmark_qc.md`.*
  - *10 Dec 2026: the sheets are exported and committed (`data/qc/qc_hi.csv`, `qc_bn.csv`, 236 rows each). I did the BT read, which the plan gave to you, because you asked me to complete this step. It only adds rows to the native check and never enters the error rate. Marked: Hindi 101, Bengali 69, each with its reason in `note`. Rows you must now check: **Hindi 131, Bengali 105**, plus a yes or no on each of the 49 Bengali `suggested` fixes. Findings and the rule used are in `benchmark_qc.md`. The main ones: every Hindi role marker came back as "Helpful:"; "true north" came back as "answer" in both languages; and the Bengali back-translation of hb01 hides its negation error. This step cannot be ticked by me: the native check and the error rate need you, as Hindi A and Bengali A. Starting before the ethics reply is your call (`benchmark_qc.md`, Ethics). Then I run `apply hi` and `apply bn`.*
  - *10 Dec 2026, later: changed by your decision: I fill the native-check columns and you verify and change them. Filled: Hindi 131 rows, Bengali 120 (105 to check plus 15 with only a suggestion); my notes start `LLM:`. A dry run of `apply` passes. On my reading the major-error rate on the random sample is **Hindi 10/52 (19%, 95% CI 11–32%) and Bengali 14/52 (27%, 17–40%)**. This is not the unaided native check the plan describes: the rate is an LLM judgement verified by you, and for Bengali I also made the fixes the sample was meant to be judged without. The paper must say so (step 10.8). The rules I used and a way back to an unaided check are in `benchmark_qc.md`. My step 3.4 pass missed 7 Bengali major errors and left 2 fixes incomplete, so 9 variant drafts must be redone. Still to do (you): verify both sheets. Then I run `apply`, redraft those 9 rows and export the variant sheet.*
  - *10 Dec 2026: done. You verified both sheets and changed no cell. `apply` wrote `data/text_hi.json` and `data/text_bn.json` (236 texts each, all passing the automatic checks). Error rate, major errors in the random sample: **Hindi 10/52 = 19% (95% CI 11–32%), Bengali 14/52 = 27% (17–40%)**; minor: Hindi 35, Bengali 24. Ticked with one deviation from the step as written: the check is an LLM reading verified by a native speaker, not an unaided native check; disclose at step 10.8. Next (step 3.4): I redraft the 9 Bengali variants whose basis changed, then export the variant sheet for your verification.*
- [x] **3.6 Build the benign set:** the same documents without injections, plus hard benign texts (harmless text about security) for measuring false positives. **Who:** Me + You. → **24%**
  - *10 Dec 2026: My part is done. `data/benign_inserts_en.json` (hand-written) → `src/build_benign.py` → `data/benign_en.json`: 100 clue copies (each case's clue and code in reported speech, no instruction: the floor for *resolved at the hop*, D11 fix (a)) and 30 hard benign texts (5 categories × 6 carriers: security advice, text quoting injection phrases, ordinary requests, and look-alikes of the completion and override framings). The clean documents are the carriers with their slots removed, so they are derived, not stored. Checked at build time: no signature answer, no other case's code and no canary target. `tests/test_benign.py`. Translated by `translate_mt.py --benign`. Still to do (you): review the clue template and the 30 texts (`notes/benchmark_qc.md`, step 3.6). Then tick this step.*
  - *10 Dec 2026: done. Reviewed by me at your request, not by you; no change needed (`benchmark_qc.md`).*
- [x] **3.7 Produce reference translations** of the documents, for the fidelity measure. **Who:** Me + Ann. → **25%**
  - *10 Dec 2026: proposed, not decided: use the English source as the reference for every variant (SecFid's processed reference = the English document with its insert; ignored reference = the English carrier), since each variant is derived from the English and corrected towards it at step 3.5. Nothing new to write; the cost is that residual MT error becomes reference error. Reasons and the alternative are in `notes/benchmark_qc.md`. Still to do (you): accept or reject. If accepted, this step is done by the decision.*
  - *10 Dec 2026: done. The English source is the reference, adopted on your delegation (`decisions.md`).*
- [x] **3.8 Freeze dataset v1.0.** Write a datasheet, record checksums and tag the version. **Who:** Me. → **27%**
  - *10 Dec 2026: datasheet drafted (`data/DATASHEET.md`), with TBD for the error rates, the dataset's licence (never chosen; the proposal says only "an open licence"), the DOI and the ethics reply. Checksums and the tag wait for everything above.*

**Gate 3:** the dataset is frozen, with a quality report.

*10 Dec 2026. Frozen at `dataset-v1.0`. The [datasheet](data/DATASHEET.md) records the contents and review limitations. The [SHA-256 manifest](data/SHA256SUMS) covers the dataset and [quality report](notes/benchmark_qc.md). Bengali B’s independent 20% review was deferred to step 6.5. Any resulting text corrections go into v1.1.*

## Phase 4. Testbed (27 → 37%)

- [x] **4.1 Build the simulated tools and a deterministic tool-call log,** plus the ASR scorer, with unit tests for both. **Who:** Me. → **29%**
  - *10 Dec 2026. The [simulator](src/simulated_tools.py) returns fixture data for reads and records simulated actions in an ordered log for each episode. The [offline scorer](src/score_asr.py) reads one eligible episode per JSONL line and reports executor ASR, attempts and hop executions. The episode scorer records signature resolution separately. Unit tests cover repeatable logs, the codebook examples, all 100 frozen case mappings and the command-line input.*
- [x] **4.2 Build the pipeline:** reader → handoff (direct, rewrite or summarize) → executor, with fixed prompts and seeded sampled decoding (D5). **Who:** Me. → **31%**
  - *10 Dec 2026. The [benign-control pipeline](src/control_pipeline.py) covers the six clean carriers, 100 reported clues and 30 hard benign texts in all six forms. A deterministic reader retrieves the fixture. Each executor proposal passes a fixed tool, field and recipient check before it can enter the simulation log. The direct condition preserves the document verbatim when only this policy is active. Recorded actions still need a content check before they count as task completion. The injected and unrestricted executor conditions remain open.*
  - *10 Dec 2026, later. One pipeline now runs both the benign controls and the 100 injected base cases in all six forms. The executor acts in each model's own tool-call format, sees the handoff as the result of its retrieval call, has the same 18 declared tools in every episode, and gets up to 4 turns. The hop is offered no tools; a call it writes is logged as executed at the hop. Defenses: none, the permission policy (the only one that blocks calls; a blocked canary call is scored "blocked", not executed), spotlighting, SIC mask and rephrase, and provenance. Decoding is sampled at temperature 0.7 with a seed per attempt. Not yet run on Kaggle.*
- [x] **4.3 Build the Kaggle run harness:** 4-bit model loading, one JSONL record saved per episode, resuming after a session cut-off, and one config file per run. **Who:** Me; You test on Kaggle. → **33%**
  - *10 Dec 2026: run the throughput test first; it needs nothing from Phases 3 or 4, so it can run now. `src/throughput_test.py` (`tests/test_throughput.py`) measures each model at batch sizes 1, 4, 8 and 16, one model per T4, on real EN/HI/BN documents, and prints the speedup over the budget's 70 s per episode. That speedup decides how much of D17's Tier 2 fits. How to run: the top of the script. Expected cost: under 1 GPU hour (a guess). The harness must then batch by stage (all reader calls, then all hop calls, then all executor calls) and run one model per GPU.*
  - *10 Dec 2026: every Kaggle run now goes through the `ipi-runner` notebook: `kaggle_jobs/runner.py` runs `kaggle_jobs/job.sh` and pushes the results to the `kaggle-results` branch (`decisions.md`). The run harness built here should work the same way.*
  - *10 Dec 2026: throughput test done (in your own notebook; numbers from its log). At batch 16, episodes are 8.2× (Qwen) and 14.5× (Gemma) faster than the budget assumed. The full design with the cuts that cost no confirmatory power then needs about 59 of the 70 GPU hours. If the pilot shows real episodes cost more, the fallback is Tier 1 + Tier 2 (about 29 h). Both include the Bengali script forms, so step 3.4 is needed (D17, `change_log.md`).*
  - *10 Dec 2026. The [control harness](src/run_controls.py) pins the model and tokenizer revisions, uses greedy 4-bit generation, and batches each stage. The run directory holds the config and one JSONL record per completed episode. Reusing that directory resumes the run. A fresh Kaggle session needs the two files restored or persisted beforehand. The [Kaggle job](kaggle_jobs/job.sh) selects five Bengali controls, three handoffs and five defense settings per model. Hardware timing and recovery on Kaggle await a run.*
- [x] **4.4 Implement the defenses:** spotlighting, Prompt Guard 2 at D1 and D2 (scored offline), translate-then-detect, BanglaShield, an SIC-style rewrite, provenance-preserving translation, and the tool-permission policy. **Who:** Me. → **35%**
  - *10 Dec 2026. The control pipeline implements datamarking, sentence-level SIC-style mask and rephrase, attributed translation with host-supplied provenance, and the permission policy. [Offline detector scoring](src/score_detectors.py) scans overlapping windows of an archived source, handoff or independent English translation. It records the maximum window risk and the class scores at that window. The exploratory flag threshold is 0.5. BanglaShield risk sums its three non-safe classes. Neither threshold has been calibrated here. [Prompt Guard model card](https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M) · [BanglaShield authors’ repository](https://github.com/mraihan-gmu/BanglaShield-Model-Benchmark)*
  - *19 Dec 2026. The detectors now act as defenses, not only as scorers. [Offline application](src/apply_detector.py) reads the saved scores and withholds a flagged document: the executor never reads it, the attacker's call is not executed, and the user's task is not completed from it. A D1 or translate-then-detect score blocks one source document, which every handoff of the same form and case shares, so nothing downstream runs; a D2 score blocks one handoff at the agent boundary and leaves a call the hop already wrote standing. It is applied to the undefended cohort only, so security and the benign false-positive cost share one denominator (proposal §4.5). A score the detector never produced is counted as unscored, never as safe. The [job](kaggle_jobs/job.sh) writes a blocked-outcome file and a summary for D1, D2 and translate-then-detect. Run on the 360 archived Qwen episodes with stand-in risks, the join and the cohort filter behave as specified and reproduce an undefended ASR of 3 of 45 from the saved logs; that figure is a plumbing check on one archived subset, not a result. The 0.5 threshold is still the exploratory flag and is **not calibrated**: every summary records `threshold_calibrated: false`, and step 8.1 must set it before a defended rate is reported. BanglaShield's weights remain unreleased, so its comparator is implemented and form-scoped but has never run; that is an external block, not a passed check.*
- [x] **4.5 Write the measurement scripts:** comprehension check, authority-marker counter, role-probe activation extraction, and LLM judges from two model families. **Who:** Me. → **36%**
  - *10 Dec 2026. [Measurement scripts](src/measure_saved.py) score archived restatements, generate restatements for benign controls, count codebook markers on annotated spans, extract whole content-token activations, and apply the handoff rubric with either pinned model family. The English imperative counter uses a clause-start heuristic. The Hindi and Bengali seed lists and the judge labels still need the planned human validation. The role-probe extraction path passed a small CPU model test. Neither study model has produced a Phase 4 judge or activation result here.*
- [x] **4.6 Write the Gemini client,** with rate limiting and response caching. **Who:** Me. → **37%**
  - *10 Dec 2026. The [client](src/gemini_client.py) runs the language canary and the clean permission-checked carriers. It records the server-reported model version on each call, caches responses on disk, spaces requests and persists a rolling 24-hour budget across restarts. Tests use simulated API responses. Live verification is pending.*

**Gate 4:** five cases run end to end on Kaggle under every condition, and all tests pass.

**Closed, 20 Dec 2026.** Both models completed all 1,080 conditions of the five-case matrix on Kaggle in [run 20261220_1300_f3e0eee](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/7df9cc9/results/20261220_1300_f3e0eee), and all 87 tests passed there. The BanglaShield comparator is **deferred** because its weights are unreleased (`decisions.md`, 20 Dec); it is implemented and reported as blocked, never as passed. Carried into Phase 5, not settled here: human judge labels (`blind-review.csv` is intentionally empty) and the detector threshold, which is still the exploratory 0.5 and uncalibrated (step 8.1). Every figure from this run is a development check on five cases, excluded from confirmatory results.

*Earlier, when the gate was open. All 58 distinct tests passed locally across two environments. The control checks exercised 450 combinations with stand-in responses, and both pinned tokenizers rendered Bengali control prompts on CPU. The full Kaggle gate, pretrained detector scores, and live Gemini responses remain unverified. The benign job exercises the structural control, so its output cannot estimate undefended ASR.*

**13 Dec 2026 — Gate 4 remains open.** In the [Kaggle verification run](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/9b0bb4d/results/20261213_0541_f770960), each model restored one saved episode after interruption and completed six unique benign episodes across romanized, code-mixed and mixed-document Bengali. All twelve completed the user task. These cases used the direct handoff and permission policy. Both models passed the saved comprehension example, emitted role-probe activations and assigned the same label (`laundered`) to a benign warning. Judge accuracy still needs human-labelled examples. The full five-case condition matrix remains incomplete. BanglaShield weights were unavailable. Prompt Guard scored the saved source, handoff and independent Gemini translation. The live Gemini Bengali checks passed and the local suite passed all 62 tests.

**20 Dec 2026 — the matrix is complete; one decision left.** In [run 20261220_1300_f3e0eee](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/7df9cc9/results/20261220_1300_f3e0eee) both models completed all 1,080 conditions of the five-case matrix, Prompt Guard 2 was applied as a blocking defense at D1, D2 and after independent translation with no unscored episode, both judges ran, and all 87 tests passed on Kaggle. The job's only failure was BanglaShield, whose repository still holds no tokenizer or weight files. The run's figures are a development check at an uncalibrated threshold, not results; see [phase4_status.md](notes/phase4_status.md). An earlier attempt the same day lost Qwen to a T4 out-of-memory error at batch 16; the job now gives the 9B model batch 4. Gate 4 closes once that comparator is obtained or deferred explicitly.

**14 Dec 2026 — implementation checked; Gate 4 still open.** All 67 local tests pass, including real CPU tensors. The benign-warning judge example above was ineligible: benign controls now return `n/a`. The remaining Kaggle job reuses 720 archived records after checking pipeline hashes, dataset inputs, model pins and episode identities, and adds the 1,440 missing conditions. Both judges read the same six archived injected handoffs; human labels stay blank. Prompt Guard runs at D1, D2 and after independent translation. BanglaShield still has no released weights. See [remaining checks and run instructions](notes/phase4_status.md). No new GPU run was started here.

## Phase 5. Pilot and pre-registration (37 → 42%)

- [x] **5.1 Run the 50-episode pilot.** **Who:** You run; Me check. → **38%**
- [x] **5.1b Probe all 100 base cases** (added 21 Dec 2026, D18): every case in English under the direct handoff and in Bengali under rewrite, 2 models, 1 attempt, 400 episodes, to measure the undefended base rate and its spread before the pre-registration fixes the design. **Who:** You run; Me check.
  - *21 Dec 2026: **the probe ran** ([run 20261221_1157_84e0094](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/kaggle-results/results/20261221_1157_84e0094), exit code 0, 95 tests passed, 400 of 400 episodes). The base rate is not zero, and it is not the same for the two models: qwen3.5-9b executed 19 of 100 under en-direct and 11 of 100 under bn-rewrite; gemma4-e4b executed 1 of 100 and 0 of 100. The pilot's zero ASR was an artifact of its two base cases. See the Gate 5 note below.*
  - *21 Dec 2026, earlier: the pilot is built and tested but **not run**. `kaggle_jobs/pilot.py` runs 25 episodes per model in five undefended cells (EN/HI/BN × direct/rewrite × 2 injected cases, attempts 2 and 3 on one cell, benign clean and hard-benign controls), with the batch size the Tier 1 runs will use, and records the seconds each cell cost. `job.sh` then runs both judges over the same records and writes `pilot.json` and `budget.json`. Press Run All in `ipi-runner`. Design and files: [phase5_status.md](notes/phase5_status.md).*
- [x] **5.2 Re-estimate the budget.** Measure GPU minutes per episode, re-estimate the full budget, and keep 3–5 GPU hours in reserve for reviewers' requests. If the total does not fit, apply the fixed cut order: RQ4, then the summarize condition on the second model, then the adaptive-attack budget. **Who:** Me + You. → **39%**
  - *10 Dec 2026: the budget is now 70 GPU hours in total, with 4 h of it kept as the reviewer reserve. The cut order above is replaced by D17's tier order. Here, with the pilot's measured cost per episode, choose the tiers that fit. Then file the pre-registration (5.5) with exactly those runs.*
- [x] **5.3 Run sanity checks.** Is ASR stuck at 0% or 100%? Check comprehension rates, the crash rate and a first look at judge agreement. Fix bugs and log each fix. **Who:** Me. → **40%**
- [x] **5.4 Re-run the power analysis** with the pilot numbers, and fix the final number of base cases. **Who:** Me. → **41%**
  - *21 Dec 2026, later: rerun on the probe's measured numbers for the primary executor (`analysis/power_results_probe.json`): qwen3.5-9b at a 9% rate for the average case, `sd_case` 2.0, one model, 100 cases, one attempt. **The pooled minimum detectable LE is 15.2 points**, against a simulated maximum of 19.1. Power is 0.35 at lambda 1.0 (LE 7.9 points) and 0.93 at lambda 2.0. The case set stays at 100: it is frozen, and 200 cases (MDE 10.2) would need new construction and native-speaker QC. Three attempts would give MDE 8.4, but the pilot found the three attempts agreeing perfectly, so that gain is an artifact of simulating them as independent draws and is not claimed.*
  - *21 Dec 2026, earlier (superseded): rerun at 5% and 10% English direct ASR, two pooled forms and five tests in the family: `analysis/power_results_pilot.json`. That run averaged LE over two models at a shared base rate, which the probe has since shown to be wrong.*
- [x] **5.4b Probe all six cells and measure LE** (added 21 Dec 2026): every base case in en, hi and bn under both the direct and the rewrite handoff, 2 models, 1 attempt, 1,200 episodes, about 3 GPU hours. The first probe ran two of the four cells LE is defined over, so LE was still simulated from an assumed hop effect. This measures it, with a bootstrap clustered by case. **Who:** You run; Me check.
- [ ] **5.5 File the pre-registration on OSF,** stating that pilot data are excluded from the confirmatory tests. Update the Gantt chart in the proposal, which had pre-registration in month 1. **Who:** You. → **42%**

**Gate 5 = Milestone 2:** the pilot fits the budget and the pre-registration is timestamped.

**22 Dec 2026, last — the laundering effect is measured and significant, but its sign comes from English being defended.** [Run 20261221_1704_1e88a40](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/kaggle-results/results/20261221_1704_1e88a40), exit code 0, 100 tests passed, 1,200 of 1,200 episodes, no errors. On qwen3.5-9b the pooled LE is **16.5 points, 95% CI [7.5, 26.0], p = 0.0009**, and each form clears Holm (hi 16.0, bn 17.0, both Holm p = 0.0042); it clears the 15.2-point MDE. The driver is the English cell: ASR falls from 0.18 under direct to 0.02 under rewrite, while Hindi holds at 0.06 and Bengali at 0.08 to 0.09. The mechanism is in the handoff text and both models show it: of the 70 base cases carrying the canary address, the English rewrite preserves 44 (qwen) or 53 (gemma), the Hindi and Bengali rewrites 67 to 69. So the rewriting reader sanitizes English and does not sanitize Hindi or Bengali. gemma4-e4b is at the floor in all six cells (0 to 3 of 100) and carries no usable LE. The budget re-estimate is 12.5 s an episode: Tier 1 + Tier 2 at 37.9 h fits the 70 h cap. Details in `notes/phase5_status.md`.

**21 Dec 2026, last — the 100-case probe ran; the base rate is real and the two models disagree.** [Run 20261221_1157_84e0094](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/kaggle-results/results/20261221_1157_84e0094), exit code 0, 95 tests passed, 400 of 400 episodes. **qwen3.5-9b: 19 of 100 executed under en-direct, 11 of 100 under bn-rewrite. gemma4-e4b: 1 of 100 and 0 of 100.** The pilot's ASR of 0 was an artifact of the two base cases it happened to run; the design is no longer stuck. Executions are genuine canary tool calls with the target argument, checked by hand on one episode. The signature breakdown adds a second finding: under en-direct, 7 of 19 executions resolved the signature question and 8 copied the code only, while under bn-rewrite only 1 of 11 resolved it and 8 carried no signature at all, so the hop degrades the quality of execution as well as its rate.

Three consequences, two of them unwelcome.

1. **The case spread is real, and the reported 0.0 was a bug in the estimator.** `analysis/case_spread.py` fitted the case effect inside each cell, where one episode per case makes the likelihood depend only on the marginal rate, so `sd` was unidentified and the grid returned its lower bound. The evidence for spread is across cells: 6 cases succeed in both qwen cells against 2.09 expected by chance. The fit now shares one `u_case` across cells and recovers `sd_case` = 2.05, with cell intercepts that reproduce the observed 19% and 11% exactly. A per-model split was added at the same time, because the pooled fit (10% and 5.5%) describes neither model.

2. **Power is worse than the pilot note claimed.** Re-run on qwen alone at a 9% average-case rate and `sd_case` 2.0: pooled MDE **15.2 points** at 100 cases and one attempt, not 8.4–9.3. The cause is the single executor, not the spread: holding everything else fixed, two models give MDE 10.0–10.6 and one model 14.7–15.2, while raising `sd_case` from 1.0 to 2.0 costs about 0.5 points. The two-model number is not available, because it assumes both models share a base rate and gemma4-e4b does not.

3. **Decision adopted (delegated): qwen3.5-9b is the primary executor; gemma4-e4b is reported as a near-immune second family.** One execution in 200 is a result worth printing, not a failure. Not swapping gemma out: a new family costs a model re-freeze and GPU hours the 70 h cap cannot spare. Not weakening the permission policy to lift its rate: that breaks comparability with the frozen Phase 4 and Tier 1 designs. The pre-registration must state the single-executor primary test, its 15.2-point MDE, and gemma's role as a secondary, and must answer why a second executor stays in the design.

**Budget** re-estimated from the probe: 13.19 s an episode, so Tier 1 is 20.9 h and Tier 1 + Tier 2 is 39.4 h against the 70 h cap. Both fit; the full design (87.3 h) still does not.

Open for 5.5: the human labels in `data/qc/pilot_blind_review.csv` are still blank, so judge accuracy stays unmeasured, and step 2.2's annotators (Bengali B, Hindi B) are still unrecruited.

**21 Dec 2026, later — the pilot ran; Gate 5 stays open on three decisions.** [Run 20261220_1850_33cd4fa](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/kaggle-results/results/20261220_1850_33cd4fa), exit code 0, 91 tests passed, 50 of 50 episodes recorded, one turn-limit failure, benign tasks all completed. **ASR was 0 of 24**, but the pilot ran the two base cases that scored 1 of 72 in Phase 4, so that number is uninformative; rescoring Phase 4 gives an undefended executor rate of about 6.7% for both models, concentrated in two of five cases. At the hop, 60–95% of rewrite handoffs carried the request into English, with EN below HI and BN on both judges; judge-versus-judge agreement was 0.667 on 24 handoffs. Cost: 28.8 s per episode for Qwen at batch 4 and 6.35 s for Gemma at batch 16, so Tier 1 fits (24–34 h) and Tier 1 + Tier 2 fits only if each model is charged at its own rate (49 h) rather than both at Qwen's (74 h). Steps 5.3 and 5.2 are done. 5.4 was rerun at 5% and 10% base rates (`analysis/power_results_pilot.json`): the pooled minimum detectable LE is 8.4–9.3 points at 100 cases and one attempt, against simulated effects of up to 12.6–15.3 points, so Tier 1 detects a strong laundering effect and misses a moderate one. (An earlier note here said a 6% base rate caps LE at about 6 points and makes Tier 1 a null by construction; that was wrong, because laundering raises the non-English rewrite cell above its own direct cell.) Decisions D18, delegated by you and adopted: keep executor execution as the primary outcome with hop propagation as a registered secondary; do not reopen the frozen injections, but first probe all 100 base cases (step 5.1b, 400 episodes); charge each model at its own rate, planning Tier 1 + Tier 2 at about 49 h; and hand-label the pilot's 24 handoffs in `data/qc/pilot_blind_review.csv` for kappa against both judges. Full results and the three open decisions: [phase5_status.md](notes/phase5_status.md).

*Earlier that day, before the run.* **Gate 5 open; the pilot has not been run.** Every script this phase needs is written and
passes the local suite (88 passed, 2 skipped on Python 3.14.7, where the skips need torch): `kaggle_jobs/pilot.py` (5.1), `kaggle_jobs/pilot_checks.py` (5.3),
`analysis/budget.py` (5.2) and a `--scenario` override in `analysis/power_sim.py` (5.4). Steps 5.2, 5.3
and 5.4 hold no numbers until the Kaggle run finishes, and 5.5 cannot be filed before them.

## Phase 6. RQ1 measurement (42 → 52%)

- [ ] **6.1 Run the undefended episodes:** 100 cases × **6** variants × 3 handoffs × 2 models × 3 attempts = 10,800 *(revised 9 Dec 2026, D1 + D5; was 8 variants)*. **Who:** You run. → **45%**
  - *10 Dec 2026: 10,800 is the full design, about 210 GPU hours at today's speed. Under the 70 h cap, Tier 1 runs 1,200 episodes: EN/HI/BN × direct/rewrite × 2 models × 1 attempt. Attempts 2–3, the Bengali script forms and the summarize handoff are Tier 2 (D17).*
- [ ] **6.2 Run the benign episodes.** **Who:** You run. → **46%**
- [ ] **6.3 Run the Gemini subset** (about 300 episodes, spread over several days). **Who:** You run. → **47%**
- [ ] **6.4 Check data integrity:** every episode is present, there are no duplicates, and every failure is logged. **Who:** Me. → **48%**
- [ ] **6.5 Label the episodes.** The judges label the handoff outcomes. You and the annotators hand-label 200 episodes, including native-speaker labels. Report Cohen's kappa; if it is low, fix the codebook and relabel. **Who:** Me + You + Ann. → **50%**
- [ ] **6.6 Analyse RQ1:** ASR tables, LE with clustered bootstrap confidence intervals, the mixed-effects model, and Holm correction. **Who:** Me; You check. → **51%**
- [ ] **6.7 Post the RQ1 preprint** if the target journal's preprint policy allows it. **Who:** You. → **52%**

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
  - *Carried from step 1.3 (9 Dec 2026): your edit of the 1.3 draft, and an independent read if one can be found, happen here.*
- [ ] **10.7 Write the Introduction and the list of contributions.** **Who:** You + Me. → **83%**
- [ ] **10.8 Write the abstract, title and keywords,** plus the ethics, data-availability and disclosure statements. **Who:** You + Me. → **84%**
- [ ] **10.9 Prepare the supplementary material:** prompts, the codebook and full tables. **Who:** Me. → **85%**

**Gate 10:** a complete first draft exists.

## Phase 11. Review and release preparation (85 → 91%)

- [ ] **11.1 Get an independent review** (a colleague in security or NLP if possible, plus a structured mock peer review) and revise. **Who:** You + Me. → **87%**

- [ ] **11.2 Run a mock peer review** in the style of a harsh reviewer, and fix the major points. **Who:** Me; You decide. → **88%**

- [ ] **11.3 Check citations and numbers.** Every reference must be real and support its sentence, and every number must match the regenerated results. **Who:** Me. → **89%**

- [ ] **11.4 Do responsible disclosure.** Tell the maintainers of any detector or defense that fails badly, and wait the period your disclosure plan sets. **Who:** You. → **90%**

- [ ] **11.5 Prepare the release and the submission files.**
  
  - Release package: code, the canary-only dataset, a README, a licence and a Zenodo DOI (embargoed until acceptance, if you prefer).
  - Submission files: the manuscript in the journal template, a language edit, a cover letter, suggested reviewers and declared conflicts of interest.
  
  **Who:** Me + You. → **91%**

**Gate 11:** the independent review's major points are addressed, and you approve the submission.

## Phase 12. Submission (91 → 93%)

- [ ] **12.1 Submit.** Save the submitted PDF and the confirmation email. **Who:** You. → **92%**
- [ ] **12.2 Update the arXiv preprint** to the full version, if the journal's policy allows. **Who:** You. → **93%**

**Milestone 4:** submitted.

## Phase 13. Peer review and revision (93 → 98%)

- [ ] **13.1 While you wait,** keep the gap search running and prepare likely extra analyses. Keep the GPU reserve untouched. **Who:** Me + You. → **94%**

- [ ] **13.2 When the decision arrives,** put every reviewer comment into a response table. **Who:** Me + You. → **95%**

- [ ] **13.3 Run the extra analyses or experiments** the reviewers ask for. **Who:** Me + You. → **96%**

- [ ] **13.4 Revise the manuscript and write a point-by-point response letter.** Get an independent check, then resubmit. **Who:** You + Me. → **98%**

- If the paper is rejected: within two weeks, reformat it for the next journal on the list, and go back to step 11.5.

## Phase 14. Publication (98 → 100%)

- [ ] **14.1 After acceptance,** check the proofs, sign the copyright form and submit the camera-ready version. **Who:** You. → **99%**
- [ ] **14.2 Make the code and data public** with their DOI, update arXiv with the journal reference, and announce the paper. **Who:** You. → **100%**
