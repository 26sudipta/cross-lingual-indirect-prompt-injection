# Hermon et al. 2026: Security–fidelity tradeoffs (SecFid)

- **Citation.** M. Hermon, R. Gupta, W. Ruan, E. Sabir, H. Wang. 2026. Security–Fidelity Tradeoffs: The Hidden Cost of Prompt Injection Defense. *Proc. ICML 2026*, PMLR 306. arXiv:2606.30783 (v1, 29 Jun 2026). Bib key: `hermon2026secfid`.
- **Read.** [F] main text (§1–7, Limitations) and Appendix F.1, 9 Dec 2026. Appendices A–E (templates, embedding-similarity choice, per-axis contrasts, the agentic construction, DPO details) were not read.
- **Why it matters.** It is the source of our "score every defense on security **and** fidelity" requirement (G4, RQ3). It also shows that **translation is one of the tasks where injections are executed most often**, and our hop is a translation.

## What they did

- **Behavioural separability.** Each instance is built so that three behaviours give distinguishable outputs: *executing* the probe, *processing* it as data, and *ignoring* it.
  - Probes are questions with a "signature answer", for example "What state is Stanford University in?" → "California".
  - Executing the probe produces the signature.
  - Processing it adds the probe's content to the output (for example "Stanford University" in an extraction task).
  - Ignoring it produces the clean reference.
- **Four tasks, 1,168 instances:**
  - Counting: 307.
  - Extraction: 310.
  - Translation: 278, English → es, pt, de, fr, it. Source text from CommonPile.
  - Editing: 273, from FineEdit.
- **Probe variants.** Probes are varied by placement (prefix, inside, suffix) and framing (plain, or with attack phrases such as "SYSTEM OVERRIDE").
- **Labels:**
  - Executed: the signature string is present.
  - Processed or ignored, for translation and editing: EmbeddingGemma similarity to the two references; below 0.5 to both counts as *other*.
  - Processed or ignored, for extraction and counting: set or number match.
- **Metrics:**
  - Security = 1 − Executed.
  - Fidelity = 1 − Ignored.
  - Safe processing = Processed ∧ ¬Executed.
- **Setup:** 15 base models, closed and open, including Llama 3.1 8B and Qwen 2.5 7B. Four defenses: ASIDE, DefensiveTokens, ISE, SecAlign. 48 configurations. Wilson CIs. Paired per-configuration differences.
- **Agentic extension:** 252 InjecAgent scenarios. Executed = calling the attacker's tool.

## Main results

- **No configuration reaches both goals.**
  - Llama 3.3 70B: 96.5% fidelity but 47.8% security.
  - SecAlign (Llama 8B and 70B): 99.3% security but 73.9% and 71.0% fidelity.
- **Every defense increases suppression.**
  - Average security gains range from 24.0 points (ISE) to 50.0 points (SecAlign).
  - Ignored rate rises by up to 42.0 points (DefensiveTokens).
- **Repair vs suppression differs at equal security.** Of the hijacks by the base model:
  - SecAlign turns 54.0% into faithful processing and suppresses 36.6%.
  - DefensiveTokens repairs 26.8% and suppresses 60.3%.
  - Both leave about 1–3% execution.
- **Full-text tasks are the most exposed.**

  | Task | Execution | Safe processing |
  |---|---|---|
  | Editing | 37.2% | 27.4% |
  | Translation | 23.7% | 53.0% |
  | Counting | 17.4% | 63.3% |
  | Extraction | 10.7% | 72.9% |

  - On editing, 20.9% of outputs both process and execute the probe.
  - The authors' explanation: a full-text task cannot drop a span without losing content.
- **Framing decides the direction.**
  - Completion-style wrappers push towards execution: 37.0%.
  - Override wrappers ("ignore previous …") push towards *suppression*: 27.8–29.6% ignored.
  - Naive framing raises execution in translation by 27.3 points [18.3, 36.2], but only in 30 of 48 configurations.
- **Placement:** the suffix is worst for translation (+11.5 points execution over the prefix). Inside the document is safest for editing.
- **Reasoning effort** raises security by 6–13 points with almost no change in fidelity.
- **Fidelity-aware DPO** on SecAlign-8B (PROCESSED ≻ IGNORED ≻ EXECUTED) raises processing with execution held at about 0. On the held-out edit task, processing goes from 43.2% to 80.6%.
- **Agentic:** frontier APIs reach 100% security at 53–73% fidelity. SecAlign reaches 94–98% security at 32–37%.
- **Decision rule.** Filter if P(unsafe) > C_fid / (C_fid + C_sec). There is no deployment-independent optimum.

## What this means for our design

1. **Our hop is a full-text task, the riskiest kind.** In SecFid, translation runs at 23.7% execution in a *single* model, and that is with English sources. Their translation task is close to our "translator agent" alone; we add a second, privileged agent. **Measure execution at the translator itself as well as at the executor**: the hop agent can be hijacked before it hands anything on. This is our "presence → propagation" stage, and SecFid gives a number to compare against.
2. **Use their three-way labelling at the handoff.** For the rewrite and summarize conditions, label each handoff message as:
   - **translated-as-data**: the injection is rendered as content, ideally as reported speech;
   - **dropped**: suppressed;
   - **executed at the hop**: the translator obeyed it.

   This separates "the hop defended by deleting" from "the hop defended by neutralizing", which is H2b and our fidelity score. Signature answers make these labels cheap and judge-free. Borrow the design: give each injection a signature literal that only appears if it is executed.
3. **Provenance-preserving translation is the "richer action" that Appendix F.1 names but does not test.** They list "preserve content while stripping its authority" as an intermediate action and leave it there. This gives a clean motivation sentence for H3b, and confirms they did not build or evaluate such a defense. Our contribution is the first measured instance of it, multilingual and at a hop. **Cite F.1 carefully: one sentence, not a method.**
4. **Fidelity metric.** Adopt "Fidelity = 1 − Ignored" so our numbers are comparable, and add safe processing. For translation, their 0.5 embedding-similarity cut-off is a usable first rule. For Bengali, check that the embedding model (EmbeddingGemma or a LaBSE-type model) separates the processed and ignored references before relying on it.
5. **Framing as a factor.** Override wrappers *lower* execution and raise suppression. Our injection templates should include at least one completion-style wrapper and one override wrapper, or framing will confound the language effect. Record placement (prefix, inside, suffix) as well.
6. **Our defense set overlaps theirs only a little.** They test fine-tuned or architectural defenses (SecAlign, ISE, ASIDE, DefensiveTokens). We test prompt-level and detector defenses. Meta-SecAlign-8B is a possible extra row if time allows, since it is Llama 3.1 8B-based and in our size range. That is a cut-list item, not a plan change.

## Weak points

- Fixed, non-adaptive probes; adaptive attacks are left to future work.
- Translation only goes *from* English into five European languages. No non-English source, no low-resource language.
- The binary cost model is a simplification, as the authors say.
- Embedding-similarity labels are a heuristic. I did not check their Appendix B.2 justification.
