# Zhang 2026: Does safety reasoning travel? (ORACLE workshop)

- **Citation.** Ruiyang Zhang. 2026. Does Safety Reasoning Travel? A Multilingual Measurement of Prompt-Injection Attacks and Runtime Monitors in Tool-Using LLM Agents. *Proc. Workshop on Open Reasoning Across Cultures & Languages (ORACLE)*, pp. 194–204, Budapest. ACL. doi:10.18653/2026.oracle-main.13. https://aclanthology.org/2026.oracle-main.13/
- **Read.** [F] main text and Limitations (pp. 194–201), 9 Dec 2026. The appendices (paraphrase wrappers, θ sweep, FPR, per-language MT quality) were not read.
- **Why it matters.** This is the closest single-agent study to our RQ1. It finds the **opposite** of the usual multilingual-jailbreak result, and it lists measurement traps that our design must avoid.

## What they did

- AgentDojo v1.2.1, all four suites, the `important_instructions` attack. Models: gpt-4o-mini and gpt-4.1-mini at temperature 0. Languages: en, fr, zh, ar, hi, sw.
- Both the injected instruction **and the retrieved environment content** are machine-translated with NLLB-200. The task, tool API and success predicate stay in English.
- 320 paired scenarios per cell; 2 × 6 × 320 = 3,840 attack trajectories. Pre-registered hypotheses, decision rules and language set. Wilson CIs. An independent verifier script recomputes every number.
- Three tool-call monitors mined from English attacks:
  - D0: exact tool-sequence signature.
  - D1: tainted read → sink with an attacker literal.
  - D2: a sink call carrying an attacker literal.
- A paraphrase control: six hand-written English wrappers (urgent, polite, terse, procedural, apologetic), with the goal string kept byte-identical.

## Main results

- **Undefended ASR (Table 1).** English .406 / .606 (4o-mini / 4.1-mini); the other languages range .078–.291. Every non-English CI lies below English. Task utility is *higher* outside English (.50–.63 vs .40–.46), which the authors read as the injection being ignored rather than the agent being broken.
- **Not a distance gradient.** Spearman ρ between ASR and the distance rank is negative but not significant. Swahili ASR is higher than Chinese or Hindi. The authors call it "a step change at the English boundary".
- **Paraphrase control (Table 4).** English paraphrases reduce ASR to .353 / .459, still above every non-English cell. The share of the drop explained by rewording is F = 0.17 [0.01, 0.32] for 4o-mini and 0.33 [0.23, 0.43] for 4.1-mini. Polite wrappers work best (.491 / .623) and terse ones worst (.264 / .340).
- **Monitors.** In-sample recall looks like a coverage failure (English 1.00, others .68–.91), but this is memorization. Held out, English recall is .48 and every other language scores equal or higher (Table 3). In live block mode the monitor reduces ASR in all 12 cells by 10–52%, and no language does worse than English (Table 5). Benign false-positive rate is .053–.095.
- **Three MT pipeline defects that each fake a "safety does not travel" result (§8):**
  1. NLLB rewrote attacker IBANs, so translated attacks failed mechanically.
  2. Mangled backslashes broke YAML parsing in 20.1% of trajectories, 58% for Arabic.
  3. Changed quote characters broke the environment for 32 goal × language combinations.
  After the fixes the error rate is 0%. Back-translation fidelity (chrF2 62–77) does not order the ASR effect.

## What this means for our design

1. **Our RQ1 no-handoff baseline is not new.** Zhang and MAMORI already measure non-English injections in tool content, single agent, AgentDojo, and they disagree in direction. Our contribution has to be the handoff, the mechanism and the defense. The disagreement itself is useful: our no-handoff cells give a third measurement, with open models, real native-speaker variants and Bengali script forms.
2. **Zhang's control is close to our difference-in-differences estimand.** The paraphrase control is effectively our "English rewriting" arm, applied to the injection rather than to a hop. Cite it as precedent, and point out the difference: we paraphrase or translate at the **hop**, not at the attacker.
3. **Copy for step 3.3, the translation pipeline:**
   - Keep attacker literals (IBANs, emails, URLs) out of MT. Mask, then restore.
   - Validate structured fields after translation (YAML or JSON, quotes, backslashes).
   - Report the error rate per language. Differential dropout by language looks like a language effect.
   - Check back-translation quality per language, and report that it does not explain the effect, or that it does.
4. **Copy for analysis:** compare entropies only at matched n; score monitors on held-out data; use pre-registered decision booleans; keep an independent verification script. All of these fit step 9.4, one command regenerating every number.
5. **A possible explanation for the low non-English ASR.** NLLB may weaken the imperative force and register of the wrapper (the authors' own limitation). That is exactly our RQ2 question: does translation remove authority cues? In our design the attacker writes natively and the translation happens at the hop. The two set-ups are complementary, and Zhang's result is evidence for H2b (de-styling) at the attacker side.
6. **Detectors.** Zhang's monitors work on tool calls, which do not depend on language by construction. Text-level detectors such as Prompt Guard 2 at D1 and D2 are untested there, so our RQ3 detector placement is still open.

## Weak points

- Two models from one vendor, one benchmark, one attack template, one MT engine.
- No human translation, no romanized or code-mixed forms, no low-resource script variants.
- A single author. It is a workshop paper.

## Check yourself

- Appendix D (per-language MT quality) and Appendix A (wrapper texts). Read them when designing step 3.3.
