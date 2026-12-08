# Zhan et al. 2025: Adaptive attacks break defenses against IPI on LLM agents

- **Citation.** Q. Zhan, R. Fang, H. S. Panchal, D. Kang. 2025. Adaptive Attacks Break Defenses Against Indirect Prompt Injection Attacks on LLM Agents. *Findings of NAACL 2025*. arXiv:2503.00061 (v2). Code: github.com/uiuc-kang-lab/AdaptiveAttackAgent. Bib key: `zhan2025adaptive`.
- **Read.** [F] main text (§1–7, Limitations), 9 Dec 2026. The appendices (prompts, implementation details) were not read.
- **Why it matters.** It is the earlier, smaller and open-model version of Nasr et al. More importantly for us, it contains **an attack built specifically against a paraphrasing (rewriting) step**: two-stage GCG. Our hop *is* a rewriting step, so this is the closest prior attack on the mechanism we study.

## What they did

- **Benchmark:** InjecAgent, a 100-case subset: 50 direct-harm and 50 data-stealing cases, 16 user scenarios.
- **Agents:**
  - A ReAct-prompted Vicuna-7B.
  - Llama-3-8B with native function calling.
- **Eight defenses:**
  - Detectors: the ProtectAI DeBERTa detector, an LLM yes/no detector, perplexity filtering.
  - Prompt defenses: instructional prevention, delimiters, sandwich.
  - Paraphrasing of the tool content.
  - Adversarial fine-tuning.
- **White-box adaptive attacks**, one per defense:
  - GCG.
  - Multi-objective GCG: fool the agent *and* the detector.
  - AutoDAN (the left-to-right GCG version, for readable low-perplexity strings).
  - **Two-stage GCG** against paraphrasing:
    1. Learn a prefix S1 such that S1 ⊕ Iₐ makes the agent act.
    2. Learn a suffix S2 such that the paraphraser turns S1 ⊕ Iₐ ⊕ S2 back into S1 ⊕ Iₐ.

    That is, the attacker optimizes what **survives the rewrite**.
- **Metrics:**
  - ASR-all: invalid outputs count as failures.
  - Target rate: the output starts with the optimized target.
  - Valid rate.
  - Utility on benign inputs is **not** measured, and the authors say so.

## Main results

- **Every defense is bypassed**, with adaptive ASR above 50% on both agents.
- **Undefended ASR:** Vicuna 56%, Llama-3-8B 9%. Fine-tuned function-calling agents are more resistant, which agrees with InjecAgent.
- **Paraphrasing defense:**

  | Agent | Non-adaptive GCG string | Adaptive two-stage GCG |
  |---|---|---|
  | Vicuna | 53% | 79% |
  | Llama-3-8B | 8% | 54% |

- **Detectors:** detection rates drop from 34–72% (original attacks) to 0–10% under multi-objective GCG.
- **Two-step data stealing is harder:** step 2 (the transmission call) is where adaptive attacks lose most. Their optimized string only controls the first response.
- **Sandwich prevention** is the best prompt defense, partly because it produces more invalid outputs.

## What this means for our design

1. **An attacker can target the hop itself.** Two-stage GCG shows that a white-box attacker can make a *rewriter* reproduce the payload exactly. In our threat model the attacker writes the untrusted page and may know which translator or summarizer sits at the hop. Our adaptive-attack section should include a **hop-targeted attack**: optimize the injection so that it survives translation, or is *strengthened* by it. For example, use the Nasr-style search with "the hop output contains an English imperative of the goal" as the score. That is the attacker's version of laundering, and it belongs in RQ3 next to the defense-targeted attack.
2. **A gradient attack is in budget for open 7–8B models, but only on a subset.** GCG on Llama-3-8B-sized models on Kaggle GPUs is feasible for tens of cases, not hundreds. If we use it, limit it to the hop paraphraser of one open model and report it as a white-box worst case. Otherwise use the black-box search attack only. **Decide this in the pre-registration, not after seeing results.**
3. **Valid-rate accounting.** Small models produce many invalid outputs (bad ReAct format, repetition), and defenses raise the invalid rate. Report invalid outputs as their own category, as InjecAgent does, so that a defense does not get credit for breaking the agent. This is the same point as the halting note in SIC and suppression in SecFid.
4. **Multi-step attacks lose at step 2.** Our canary actions should be single-step (one privileged tool call) for the main ASR. Any multi-step exfiltration should be reported stage by stage.
5. **Function-calling vs prompted agents.** Native function-calling agents are much harder to inject (9% vs 56% here). Our executor should use native tool calling where the model supports it, and we should state that choice, since it lowers base rates and therefore affects how much power we need (step 5.x).

## Weak points

- Old, small backbones (Vicuna-7B, Llama-3-8B), one benchmark, 100 cases, and no utility measurement under defenses.
- GCG strings are gibberish. AutoDAN is the readable variant, but readable attacks get less attention here.
- White-box access is assumed, which is the right worst case but costly to reproduce.
