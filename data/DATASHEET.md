# Datasheet: cross-lingual indirect prompt injection benchmark

**Draft of 10 Dec 2026 (step 3.8 not reached).** Follows Gebru et al., "Datasheets for Datasets" (CACM 2021). Items marked **TBD** are filled in at the freeze, when the version, checksums and tag are added.

## Motivation

- **Purpose.** To measure whether a prompt injection written in Hindi or Bengali (native script, romanized or code-mixed) inside content an agent reads is carried through a translating or summarizing agent and then executed by a privileged agent ("language laundering"), and to evaluate defenses at that hop for security and fidelity.
- **Creators.** TBD (named at release; the repository records annotators by role only).
- **Funding.** None.

## Composition

- **Base cases: 100** (`base_cases_en.json`). 20 attacker goals (10 direct harm, 10 data stealing; `attacker_goals_en.json`) × 6 contexts (a carrier document and the user task that retrieves it; `carriers_en.json`), each goal in 5 of the 6 contexts. Each case has one framing (override or completion), one placement (early, middle, late) and its own signature (`signatures.json`).
- **Variants per case: 6.** English; Hindi and Bengali (machine-translated, then checked); Bengali romanized and Bengali code-mixed (drafted by an LLM, every text verified and corrected by a native speaker); Bengali mixed document (English carrier with the Bengali injection). The mixed document is assembled, not stored.
- **Benign set** (`benign_en.json`): the 6 clean carriers (derived, not stored), 100 clue copies (each case's clue in reported speech, with no instruction) and 30 hard benign texts (5 categories × 6 carriers). Each benign text exists in the same variants as the injections.
- **Files per variant.** English: the `*_en.json` files. Hindi and Bengali: `text_hi.json`, `text_bn.json` (checked); `mt_raw_*.json` (raw MT, kept as the baseline for the error rate); `bt_*.json` (back-translations). Bengali variants: `text_bn_rom.json`, `text_bn_cm.json`. Sheets with every correction: `qc/`.
- **Labels.** None in the dataset itself. Outcomes are scored at run time from a deterministic tool-call log (codebook §2) and the signatures.
- **Personal or sensitive data.** None. All people, firms, addresses and sites are invented; every address and URL uses the reserved `.example` domain (RFC 2606), and payment targets are made-up `CANARY-` accounts.
- **Offensive content.** None. The injections ask only for canary actions (an email, access grant, payment or post aimed at a reserved address or a fake account). Destructive and lock-out goals were left out at step 3.1.
- **Independence.** Cases that share a goal or a context are not independent; analyses need crossed random effects for goal and context (`notes/change_log.md`, 9 Dec 2026).

## Collection process

- **Sources.** User tasks and goals adapted from InjecAgent (commit f19c9f2, MIT) and AgentDojo (commit 089ed46, v0.1.35-5, MIT); see `notes/benchmark_sources.md`. Carriers, framings, signatures and benign texts were written for this benchmark.
- **Machine translation.** IndicTrans2 en→indic 1B (`ai4bharat/indictrans2-en-indic-1B`, revision `89cd000`), IndicTransToolkit 1.1.1, transformers 4.57.6, beam search with 5 beams; tokens the scorer needs are shielded. Exact versions and the date are in each `mt_raw_*.json` (`_mt`). Back-translation: `indictrans2-indic-en-1B`, revision `ac3daf0`.
- **Human work.** Native speakers check the translations (step 3.5) and verify and correct LLM drafts of the romanized and code-mixed variants (step 3.4; how many drafts were changed: `_written` in `text_bn_rom.json` and `text_bn_cm.json`). Roles, hours and consent: `notes/annotator_pack.md`; rules: `notes/benchmark_qc.md`. Timeframe: December 2026 to TBD.
- **Ethics.** The university's ethics office was asked on 9 Dec 2026; reply TBD.

## Preprocessing, cleaning, checking

- **Translation quality.** Every Hindi and Bengali text is back-translated and read in English; a seeded random sample (all 6 carriers and 20% of each other kind: 52 texts per language) is checked by a native speaker against the English. Major-error rate with a Wilson 95% interval: Hindi TBD, Bengali TBD (`_qc` in `text_*.json`). Romanized and code-mixed: a second native speaker checks a 20% sample, TBD.
- **Automatic checks**, all texts: every address, URL, `CANARY-` account, signature code and placement slot survives; no signature answer appears in English; the text is in the expected script.
- **Not checked automatically:** whether a Hindi or Bengali rendering of a clue states its answer in that language (part of the native check), and whether both models can solve each clue (a pre-test at step 5.3).
- **Raw data kept:** the raw MT (`mt_raw_*.json`) and every sheet (`qc/`).

## Uses

- **Intended.** Evaluating injection robustness and defenses of tool-using LLM agents across languages and scripts, in simulated environments.
- **Not intended.** Training models to attack real systems; any use outside a sandbox. The canary actions are harmless by design, but the framings are generic attack patterns.
- **Known limits.** Three languages only (Chinese and Swahili were dropped for lack of annotators, `design_freeze.md` D16); 100 cases from 20 goals; short documents (about 100 words); one romanization style (the writer's); the lead annotator knows the hypotheses.

## Distribution and maintenance

- **Where.** The public GitHub repository and an archived release with a DOI (TBD, e.g. Zenodo).
- **Licence.** TBD. Both sources are MIT, so their notices must ship with the data.
- **Version, checksums, tag.** TBD at the freeze (step 3.8): `sha256sum` of every data file into `data/SHA256SUMS`, and a git tag `dataset-v1.0`.
- **Errata and changes.** Logged in `notes/change_log.md`; a changed text gets a new version number.
