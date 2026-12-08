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
