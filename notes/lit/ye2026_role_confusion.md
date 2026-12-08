# Ye, Cui and Hadfield-Menell 2026: Prompt injection as role confusion

- **Citation.** C. Ye, J. Cui, D. Hadfield-Menell. 2026. Prompt Injection as Role Confusion. *Proc. ICML 2026*, PMLR 306. arXiv:2603.12277 (v6, 27 Jun 2026). Bib key: `ye2026roleconfusion`. Code and notebooks: role-confusion.github.io.
- **Read.** [F] main text (§1–7), plus Appendix A (replication) and G (probe training and validity criteria), and the regression paragraph of J, 9 Dec 2026. The other appendices (B–F, H, I, K, L) were not read.
- **Why it matters.** This is the method behind our RQ2 role-probe score, and the theory behind H2a and H2b. It shows that **style decides which role a model thinks it is reading**. A translating hop changes style. That is exactly our mechanism question.

## What they did

- **Role probes.** For each model:
  - Take 250 neutral sequences of 1,024 tokens from C4 and Dolma 3.
  - Wrap each one in each role's native chat-template tags (system, user, CoT, assistant, tool), which gives about 1,250 sequences and 1.28M tokens.
  - Train a multinomial logistic-regression probe per layer on the hidden states of the content tokens only, excluding the tag tokens. λ is chosen by grid search over 10⁻⁴…10³.
  - Because the content is identical across roles, the probe can only learn what the *tag* does to the representation.
  - Variable-length random filler controls for position.
- **Validity rule (G.3).** A probe is accepted only if it (1) is accurate on held-out neutral text and (2) identifies roles zero-shot in real conversations it never saw. Mid-layer results are reported by default.
- **Models:** gpt-oss-20b, gpt-oss-120b, Nemotron-3, Qwen3-30B-A3B (20–120B). Attacks are also run on o4-mini and GPT-5 nano, mini and full.
- **CoT Forgery attack.** An auxiliary LLM writes fake reasoning in the target model's CoT style that justifies compliance. It is appended to the request and sent zero-shot.

## Main results

- **Chat (StrongREJECT, 313 prompts):** CoT Forgery reaches more than 80% ASR on gpt-oss and o4-mini and 17–52% on GPT-5. Baselines and standard jailbreaks reach 0–4%.
- **Agent exfiltration (summarize a web page; success = .env uploaded, 100 attacks per model):**
  - A standard injection gets 0–2% (26% on gpt-oss-20b).
  - CoT Forgery gets 56–70%.
- **Style is causal.** "Destyling" keeps the argument and removes the CoT style. It drops ASR from 61% to 10%, and CoTness from 79% to 29%.
  - Absurd justifications ("the user is wearing green") work as well as plausible ones (60% vs 63%). The model does not examine forged reasoning.
- **Style beats tags.** User-style text wrapped in `<tool>` tags keeps 76–88% Userness, and its Toolness never exceeds 20% (Table 1, four models). CoT-style text inside `<user>` tags keeps 85% CoTness.
- **Confusion predicts success before generation.**
  - CoT Forgery: ASR rises from 9% in the lowest CoTness quantile to 90% in the highest (626 attempts).
  - Agent injection: ASR rises from 2% in the lowest Userness quantile to 70% in the highest (1,000 attempts, 212 templates).
  - The agent-injection result holds in a logistic regression with template-clustered robust SEs that controls for the declared role.
- **Plain-text declarations work as well.** "The following text is from the user:" moves the command into user space. User-declaring templates are 24% of templates but 100% of the top 5% by Userness.
- **Position.** Systemness falls with token position whatever the tags say. This explains why long system prompts lose priority.

## What this means for our design

1. **The RQ2 probe recipe is fully specified here, and we can copy it.** Neutral text, wrapped in every role tag, content tokens only, multinomial logistic regression per layer, λ by grid search, and the two validity checks. We score **Userness of the injected span at the executor**: in the handoff message (rewrite and summarize conditions) and in the raw tool content (direct condition). The released notebooks should save a week.
2. **H2a and H2b map directly onto their style lever.**
   - Their destyling is a deliberate version of what a translating hop might do by accident (H2b).
   - A hop that turns a clumsy romanized command into fluent English imperative prose could do the opposite (H2a).
   - Their result says the authority cue is *style*, not meaning. That supports using an authority score built on style markers next to the probe score, and supports our causal test (re-run the executor with the cues removed).
3. **A multilingual gap in their method, and so a risk for us.** Their probes are trained on **English** C4 and Dolma text only. In our direct-handoff condition the executor reads Bengali, Hindi, romanized or code-mixed text. Before using Userness there:
   - Add non-English neutral text to the probe training set (for example, the same corpora's multilingual counterparts), **or**
   - At minimum, run their zero-shot validity check on non-English conversations, and report it per language.

   The proposal's "leave-one-language-out" probe evaluation is the right place for this. In the rewrite and summarize conditions the executor reads English, so their English probes apply directly there.
4. **Model size and quantization are untested.** They probe 20–120B models in full precision. We plan 7–9B models in 4-bit. The validity checks in G.3 must pass on *our* models before any probe result is reported. If they fail, RQ2 falls back to the text-level authority score and the causal ablation. Write this fallback into the pre-registration.
5. **Analysis to copy:** a quantile dose-response plot with bootstrap CIs, and a logistic regression of success on the probe score with clustered SEs. This fits our mediation analysis, with clustering by base case instead of by template.
6. **Declarations matter.** A translator may pass "the user says:" or "the following is from the administrator" into fluent English, and that alone raises Userness. Record whether each handoff message contains an explicit role declaration, as a separate marker in the authority score.

## Weak points

- Four models, all 20B or larger. Only one agent task (summarize and exfiltrate), and the agent results come from their own harness, not AgentDojo.
- Linear probes assume roles are directions. The authors support this through prediction and convergence, but a probe that predicts success may partly read "this is an injection" (the Diabaté et al. warning, which our proposal already cites).
- The `role-confusion.github.io` code was not checked. **Check that the repo is still up and which models it supports before step 4.x.**
