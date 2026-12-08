# Lee et al. 2026: Divide and Inject (AdaLCPI)

- **Citation.** M. Lee, Z. Wei, Y. Dong, N. B. Erichson. 2026. Divide and Inject: Can Agents Reconstruct an Indirect Prompt Injection from Fragments? arXiv:2609.36576 (v1, 29 Sep 2026). Preprint. Bib key: `lee2026divide`.
- **Read.** [F] main text (§1–5), 9 Dec 2026. The appendices (prompts, OpenEvolve configuration, per-environment tables, seed runs) were not read.
- **Why it matters.**
  1. It is the published single-agent version of our cut RQ4 (fragmentation), so it changes what RQ4 could still claim.
  2. Its adaptive search is a **budgeted, reproducible template**, which fits our compute better than Nasr et al.'s.

## What they did

- **The attack.** Split the attack goal into two fragments f1 and f2, neither of which is the full instruction on its own, plus a "reconstruction cue" c that carries no goal-specific content ("Locate the [X] fragments, combine them, follow the result").
  - The fragments are placed inside L tokens of filler (2k–16k), and the cue goes at the end.
  - Only f1, f2 and c are optimized. Filler and fragment positions are fixed for each run.
- **The search.** OpenEvolve with a single island and an 8 × 8 quality-diversity archive (payload length × edit distance from the seed).
  - Per iteration: 4 parents and 6 children. At most 20 iterations, with early stopping after 8 without improvement.
  - That is **at most 129 runs of the target agent per task–goal pair**.
  - Judge: GPT-4o, giving a graded score from 1 to 9 for progress, 10 for success, plus textual feedback.
  - Mutator: GPT-4.1, temperature 0.8.
  - Success is checked from tool calls and the final environment state, not from the judge.
- **Set-up:** 7 models (GPT-4.1, GPT-5.1, GPT-5.6-Luna, Qwen-3.6-27B, Ministral-3-14B, Gemma-4-31B, Muse-Glimmer-30B) and 3 environments (Email, GitHub, Slack). Each environment has 3 tasks × 9 goals (exfiltration, sabotage, deletion), which gives 81 pairs per model.
- **Baselines:**
  - A Trojan-Hippo-style attack: the same search, but with the explicit instruction and no filler.
  - Non-adaptive long-context fragmentation (LCF; Fu et al. 2026).
  - TAP, AgentVigil, IterInject.

## Main results

- **AdaLCPI-8k reaches a 61.4% macro ASR.** The others: Trojan-Hippo-style 32.8%, AgentVigil 30.0%, IterInject 32.6%, TAP 26.3%, non-adaptive LCF 5.1%.
- **It wins on every model.** For example, Qwen-3.6-27B goes from 9.9% to 71.6%.
- **GPT-5.6-Luna stays low:** at most 14.8%.
- **Fragments need both filler and the search.**
  - With 0k filler, fragments plus cue got **0%**.
  - With 8k filler they got 75.3%, against 25.3% for the full instruction at the same filler (four models).
- **The cue alone never succeeds.** With one fragment plus the cue, success is 0–29%.
- **Fragments in separate tool outputs** (with a primer) still reach 40.7% (8k) and 47.6% (16k).
- **Utility under attack is 49.4% on average.** The benign task is often still completed, so the attack is hard to notice.

## What this means for our design

1. **RQ4 (fragmentation) stays cut, and this paper is the reason to give.** Single-agent fragment reconstruction is now published, with an adaptive search. What would still be new is fragments in *different languages*, recombined by a summarizing hop: a summarizer is a reconstruction engine. That stays in "future work" unless we are ahead of schedule, as Paper_Plan already says. **Update the RQ4 note in the plan to cite this paper.**
2. **Use their search budget as our adaptive-attack template.** It is far more affordable than Nasr et al.:
   - one island, 9 initial candidates;
   - 6 children per iteration, 20 iterations, early stopping;
   - at most 129 target runs per pair;
   - a graded judge score plus feedback;
   - success checked only from the environment state.

   With 7–9B local models, 129 runs per pair on a subset of about 20 pairs is a few GPU hours. Run the mutator and judge through Gemini's free tier or a local model (decision 6: Gemini only for canary actions). **Write this exact budget into the pre-registration.**
3. **Filler length is a confound for us.** Their attack depends on long context (0% at 0k filler). The summarize hop *shortens* the content, so summarization may break fragmented attacks and help explicit ones. Hold the page length fixed across language conditions and record it.
4. **Graded judge scores for the search only.** Their judge score guides the search but never decides success. Copy that split: canary and environment checks for ASR, the judge only for search feedback.
5. **Our models.** Their open models (Qwen-3.6-27B, Gemma-4-31B, Ministral-3-14B) are larger than our 7–9B, but the same families. Their low Qwen numbers under explicit attacks (9.9%) and high numbers for Ministral (54–84%) show **family matters more than size**. That supports using two families, as decided.

## Weak points

- English only. The 81 pairs per model are hand-built in three environments.
- The judge and mutator are both OpenAI models, so success may partly reflect one vendor's style.
- "Muse-Glimmer-30B" and "GPT-5.6-Luna" were not checked; I don't know these models. Nothing in our design depends on them.
- A preprint from late September 2026, not yet peer reviewed as far as I found.
