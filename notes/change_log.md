# Change log

Problems a later step finds in an earlier one. One entry each: date, what was wrong, the step where it was fixed, which results it affects.

## 2026-12-08: citation errors in proposal v2 and the gap analysis (found in step 0.4)

- **What was wrong.** Four citing sentences in proposal v2 misstated their source, and five were imprecise; details in `notes/reference_check.md`. The worst: Table 1 and the gap analysis (`Deep_Research_v2_Gap_Analysis_2026-12-08.md`, the Sun row in the Section 1 table and the comparison table) said Sun & Miceli-Barone used English injections only. They wrote the injection in the source language (EN, DE, FR, RO, RU). The error was made when the gap analysis was written.
- **Where fixed.** Step 0.4: `proposal_v2.tex`, `references.bib` and the rebuilt PDF (`proposal_v2/proposal_v2.pdf`, copied to `Research_Proposal_Cross-Lingual_Prompt_Injection_v2.pdf`). The gap analysis is corrected in place, with the correction marked.
- **What it affects.** No results yet. The gap claim still stands: Sun & Miceli-Barone attack the translator itself, with high-resource languages, and have no downstream agent. But the paper must not say prior translation attacks were English-only. The Diabate rewording (91% = executed or propagated, not "propagated to the executor") matters for how the English-paraphrase control is motivated in RQ1. If the supervisor already has the earlier v2 PDF, send the new one.
