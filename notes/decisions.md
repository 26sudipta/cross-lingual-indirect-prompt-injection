# Decisions

Dated decisions on scope, design and submission (step 0.1 onward). One entry each: date, decision, who agreed, why.

## Agenda for the first supervisor meeting (step 0.1), prepared 8 Dec 2026

Nothing below is decided yet. Each item has a suggested answer to react to. After the meeting, fill in the decision, the date and who agreed, and move it to "Decided" below.

Bring the rebuilt proposal (`Research_Proposal_Cross-Lingual_Prompt_Injection_v2.pdf`): nine citing sentences were corrected on 8 Dec 2026 (`reference_check.md`). If the supervisor read an earlier copy, say what changed.

**Also tell the supervisor (added 9 Dec 2026):** the related work in that PDF is already out of date. The step 1.1 search found published studies of non-English injections in agents' tool content, most importantly MAMORI (IEEE IDAP 2026) and Zhang (ACL ORACLE workshop 2026), which reach opposite conclusions, and a new dataset of Bengali and Hindi injections (BhashaInject). The core idea, a translating or summarizing agent in the middle, is still not found. See `notes/gap_search_log.md`. Step 1.3 rewrites Section 2.

1. **Core scope.** Suggested: RQ1 (measurement), RQ2 (mechanism) and RQ3 (defense) are the paper. RQ4 (split instructions in two languages) runs only if the main runs finish under budget, and is otherwise left for follow-up work.
   Decision: ____

2. **Journal shortlist.** Suggested: keep the proposal's order: IEEE TIFS if the mechanism and defense results are strong, IEEE TDSC as the alternative, Computers & Security if measurement and defense are the main result. TALLIP is Q2 and kept only for a later language-focused paper. Confirm quartiles against the university's list. The final choice is made at step 10.1, after the results.
   Decision: ____

3. **Author order.** Suggested: you first, supervisor last; agree now who else (for example the annotators) would earn authorship.
   Decision: ____

4. **Meeting frequency.** Suggested: every two weeks, plus a meeting at each gate in the plan.
   Decision: ____

5. **Compute budget.** The proposal says "about 30 GPU hours are available" (Section 6). Checked on 9 Dec 2026: Kaggle gives **30 GPU hours per week**. The whole planned workload (Table 2: about 14 to 31 GPU hours) fits in one to two weeks, so the fixed order of cuts in Section 6 is no longer needed. Use the spare quota, or keep the design as it is?
   Suggested: keep the core design. At the design freeze (Phase 2), decide whether to add (a) repeated runs to measure run-to-run variance and (b) a third model family, to show the effect holds beyond two families; confirm both after the pilot (Phase 5) has measured real costs. Keep RQ4 optional. Correct the sentence in Section 6.
   Decision: ____

6. **Gemini under its free-tier terms.** The terms forbid bypassing Google's protective measures, and free-tier prompts may be read by reviewers. Is a simulated injection test with canary actions acceptable?
   Suggested: yes, limited to the planned 300-episode subset, canary actions only, no jailbreak content; drop Gemini if the supervisor or the university is unsure.
   Decision: ____

7. **Pre-registration timing.** The proposal's Gantt chart puts pre-registration in month 1; the plan files it after the pilot (step 5.5, end of January), with pilot data excluded from confirmatory tests.
   Suggested: file after the pilot, and update the Gantt chart.
   Decision: ____

8. **Ethics review.** All tools are simulated and no real people are involved, but annotators (native speakers labelling Hindi and Bengali) are.
   Suggested: ask the university now whether annotation work needs review (plan step 2.6), so that it does not delay Phase 5.
   Decision: ____

9. **Month-3 preprint.** The proposal posts the RQ1 results on arXiv at the end of month 3.
   Suggested: agree in principle now; confirm at step 6.7 once the target journal's preprint policy is checked.
   Decision: ____

10. **Timeline.** Six months, December 2026 to submission at the end of May 2027.
    Suggested: confirm, and agree what is cut first if it slips (RQ4 first, then the adaptive-attack subset).
    Decision: ____

## Decided

- **2026-12-09: the GitHub repository is public.** Decided by: you (the plan had said private). Why: your choice when pushing. Consequence: the proposal, notes and later the code and canary-only dataset are visible to anyone before publication. Tell your supervisor at the meeting.
- **2026-12-09: no AI co-author lines, AI assistant files or AI credit text in the repository.** Decided by: you. How the manuscript discloses AI use is a separate question for step 10.8 (journal policy).
