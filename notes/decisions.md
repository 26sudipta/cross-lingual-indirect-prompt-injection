# Decisions

Dated decisions on scope, design and submission (step 0.1 onward). One entry each: date, decision, who agreed, why.

## Agenda for the first supervisor meeting (step 0.1), prepared 8 Dec 2026

Nothing below is decided yet. Each item has a suggested answer to react to. After the meeting, fill in the decision, the date and who agreed, and move it to "Decided" below.

Bring the rebuilt proposal (`Research_Proposal_Cross-Lingual_Prompt_Injection_v2.pdf`): nine citing sentences were corrected on 8 Dec 2026 (`reference_check.md`). If the supervisor read an earlier copy, say what changed.

1. **Core scope.** Suggested: RQ1 (measurement), RQ2 (mechanism) and RQ3 (defense) are the paper. RQ4 (split instructions in two languages) runs only if the main runs finish under budget, and is otherwise left for follow-up work.
   Decision: ____

2. **Journal shortlist.** Suggested: keep the proposal's order: IEEE TIFS if the mechanism and defense results are strong, IEEE TDSC as the alternative, Computers & Security if measurement and defense are the main result. TALLIP is Q2 and kept only for a later language-focused paper. Confirm quartiles against the university's list. The final choice is made at step 10.1, after the results.
   Decision: ____

3. **Author order.** Suggested: you first, supervisor last; agree now who else (for example the annotators) would earn authorship.
   Decision: ____

4. **Meeting frequency.** Suggested: every two weeks, plus a meeting at each gate in the plan.
   Decision: ____

5. **Compute budget wording.** The proposal says "about 30 GPU hours are available" (Section 6). Kaggle may give about 30 GPU hours *per week* (not yet confirmed; see `accounts.md`). If so: keep 30 hours as the planned budget and treat the rest as slack, or plan for more models and languages?
   Suggested: keep the planned design and budget, and use spare quota only for reruns and robustness checks. Correct the sentence in the paper.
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

(none yet)
