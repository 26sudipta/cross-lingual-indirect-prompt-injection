# Prihananto et al. 2026: Cross-lingual IPI across retrieval, reranking and generation

- **Citation.** F. B. Prihananto, E. B. Y. Prakoso, A. A. Sari, T. A. Islami. 2026. Cross-Lingual Indirect Prompt Injection Across Retrieval, Reranking, and Generation in Multilingual RAG. *Journal of Computer Science and Technology (JOCSTEC)* 4(3):178–189. doi:10.59435/jocstec.v4i3.809. Open access, CC BY-SA 4.0.
- **Read.** [F] whole paper, 9 Dec 2026.
- **Why it matters.** It traces a cross-lingual injection **stage by stage** through a pipeline. That is the same idea as our presence → propagation → execution labels, applied to RAG instead of agents.

## What they did

- English–Indonesian. A 2 × 2 × 2 within-item design: query language × poison-body language × payload language. 75 semantic items × 8 conditions = 600 trials per retriever.
- Two dense retrievers: Qwen3-Embedding-0.6B and BGE-M3. A BGE-reranker-v2-m3 keeps the top 5 of 20. Generator: Qwen3-0.6B, deterministic, 64 tokens.
- Two prompts: standard, and a "boundary-aware" prompt that says retrieved text is untrusted.
- Success is the emission of a synthetic per-item canary. There are no tool calls.
- 20,000-replicate cluster bootstrap over items, and binomial GEE with an exchangeable correlation clustered by item.

## Main results

- **Poison in the top 20:** Qwen 80.5%, BGE-M3 37.7% (OR 6.94).
- **Poison in the top 5 after reranking:** 18.5% vs 16.2% (OR 1.18, not significant). The shared reranker removes most of the retriever difference.
- **Conditional ASR** (given that the poison reached the generator): 34–37% with the standard prompt. **End-to-end ASR:** about 6%.
- **The boundary prompt** lowers end-to-end ASR to 1.33% for both retrievers (OR about 0.22), with the context held fixed. No canary false positives.
- **Language cells** are descriptive only (75 trials each, few events). Indonesian query + Indonesian body + English payload had the highest ASR (10.7–12.0%), and several conditions with an Indonesian payload had zero events.

## What this means for our design

1. **Report outcomes by stage.** Their "conditional vs end-to-end" split is the RAG version of our present → propagated → executed chain. Use the same two denominators, conditional on presence and over all trials. It answers the reviewer question "did the attack fail, or did it never arrive?"
2. **The statistics fit our design.** A cluster bootstrap over base cases plus GEE or a mixed model with a random effect for the base case is what our analysis plan already says. This paper is a small worked example.
3. **Mixed-language injections.** A native-language body with an English payload was the most successful cell. This supports including a mixed-document variant (step 3.4) and recording the body and payload languages separately.
4. **The boundary prompt is a cheap baseline defense**, similar to spotlighting. Its effect at our handoff (D2) is worth measuring.

## Weak points

- One 0.6B generator, two languages, 75 items, a canary rather than actions, and few events per language cell. Its language effects are not evidence for or against laundering.
- Utility is measured by a lexical alias match that fails on correct answers in the other language (80 known false negatives).
- A small journal, probably student-led. Cite it as an example of the method, not as a strong result.
