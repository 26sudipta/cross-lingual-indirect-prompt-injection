# Cross-Lingual Indirect Prompt Injection in Multi-Agent Systems
## Second deep research: gap re-check and a wider research area

*Date: 8 December 2026 · Builds on: `Research_Proposal_Cross-Lingual_Prompt_Injection.pdf` (October 2026) · About 120 search results screened, 47 works cited below, 11 read in full or through a full-paper summary · Confidence: medium-high that the core gap is still open *[lowered to medium on 9 Dec 2026, step 1.1: see the note below]*; medium for the wider gaps (based on targeted searches, not an exhaustive review)*

> **Correction, 9 Dec 2026 (step 1.1).** This analysis searched mainly arXiv. A search of Semantic Scholar, OpenAlex and the ACL Anthology found at least eight studies (most not on arXiv) that put injections written in other languages into a single agent's tool or retrieval content, among them MAMORI (IEEE IDAP 2026), Zhang (ACL ORACLE workshop 2026) and the BhashaInject dataset (Zenodo, 2 Dec 2026). The claims below that this channel has been studied only in English are wrong. The core combination (a translating or summarizing agent between the reader and a privileged executor) is still not found. Details: `notes/gap_search_log.md`, `notes/change_log.md`.

Read-depth tags used throughout: **[F]** full text read, **[S]** alphaXiv's AI-generated full-paper report read (numbers should be checked in the PDF), **[A]** abstract only.

---

## 0. Bottom line

1. **The core gap is still open as of 8 December 2026, as far as my searches reach.** I found no paper that puts a non-English injection (especially low-resource, romanized or code-mixed) into untrusted tool content, passes it through an agent that translates or summarizes it, and measures whether a privileged downstream agent executes it.
2. **The neighbourhood has filled in quickly since October.** At least eight papers from September to December 2026 each cover one adjacent slice (Section 1). A paper that only measures attack success will now look thin to reviewers at IEEE TIFS or TDSC.
3. **Best upgrade.** Change the question from *"does language laundering happen?"* to *"why does a translation step change how much authority an injected instruction carries, and how can an agent translate faithfully without passing that authority on?"* That gives three parts: measurement, mechanism and a defense. Use a difference-in-differences estimand (Section 4.2) so that the effect of translation is separated from the effect of any paraphrasing hop.
4. **Two corrections to the October proposal.**
   - MAPS (Hofman et al., 2025) was not cited. It is a multilingual agent *security* benchmark and must be discussed. It does not close the gap (Section 1).
   - ACM TALLIP is **Q2** (SJR 2025: 0.574), not Q1. Remove it from the Q1 target list (Section 6).

---

## 1. What changed since the October proposal

| Work | What it does | Overlap with your RQs | What it leaves open |
|---|---|---|---|
| **MAPS**, Hofman et al., arXiv 2505.15935 (2025) **[S]** | Translates GAIA, SWE-bench, MATH and Agent Security Benchmark into 11 languages. Reports up to 27% higher attack success outside English. Pre-translating to English recovers part of the loss, but a gap of about 14 points remains (per the summary). | RQ1 at the single-agent level | Only the **user's task** is translated. Adversarial content and the environment stay in English. Single agent. Hindi is the only low-resource-leaning language, and there is no romanized or code-mixed text. |
| **LinguaGuardBench**, Demirkiran & Ernstberger, arXiv 2610.22244 (Oct 2026) **[F, first part]** | Translates only the *user request* into German, French, Turkish, Swahili and Amharic, and tests 19 step-level agent guards. Verdict flips grow as the language gets rarer (+1.5 pp for French, +4.4 pp for Amharic among guards under 13B). Purpose-built agent guards are the most sensitive. | RQ3 (guards) | Varies the **trusted** channel. The authors call the untrusted channel (tool outputs) "well studied", but that study has been in English *[wrong; corrected 9 Dec 2026: MAMORI and Zhang (ORACLE 2026) test non-English tool-output injections; see `notes/gap_search_log.md`]*. No multi-agent setup and no translation node. Its controls (pre-registration, English-paraphrase control, placebo, repeated runs to measure noise) are worth copying. |
| **BrowseSafe++**, Chen et al. (Perplexity/Purdue), arXiv 2610.17457 (Oct 2026) **[F, partial]** | 38,675 real-world injection/clean page pairs. In 24.4% of pairs the injection shares no language with its page. Trains 0.8B detectors. Adapted attacks reach up to 95.41% success. | RQ3 (detectors), threat realism | Injection-language counts: English 34,457, Hindi 18, and **0 for Bengali, Tamil, Telugu, Kannada and Swahili**. Single browser agent. The pages were gathered with an LLM classifier plus 25 regex cues, so low-resource injections may be under-collected by design. That last point is my inference, not the authors' claim. |
| **Presence vs. compromise**, Diabate et al., arXiv 2612.04649 (2 Dec 2026) **[F]** | Planner→worker→executor pipeline on Qwen models. A third (paraphrasing) hop cut execution from 67% to 22% while propagation stayed at 91%. "Destyled" injections (authority markers removed) were mostly resisted. A probe reads injection *presence* at an executor that never saw the document, but adds little for predicting *execution*. | RQ1 and RQ2 metrics | English only, one model family. **Translation is a kind of paraphrase hop**, so whether it de-styles (an accidental defense) or re-styles (laundering) is untested. |
| **English-Forcing Tax**, Agrawal et al., arXiv 2609.15079 (Sep 2026) **[F]** | Shows that LangChain, AutoGen and CrewAI default to English handoffs between agents. English-forced pipelines lose up to 30.6 EM points (Hindi) against native routing. | Supports the realism of the threat model | Accuracy only. No attacks. |
| **Prompt Injection as Role Confusion**, Ye, Cui & Hadfield-Menell, ICML 2026, arXiv 2603.12277 **[S]** | Models infer who is speaking from *style*, not role tags. Stripping style cut forged-reasoning attack success from about 61% to 10% (per the summary). Role probes predict injection success. | Mechanism (new RQ2) | English only. Whether translation changes the perceived role or authority of an injected instruction is untested. |
| **SecFid**, arXiv 2606.30783 (Jun 2026) **[A]** | Security-fidelity trade-off: defenses block injections by suppressing untrusted text, which breaks tasks that must preserve it, **"such as translation"**. No model or defense reaches both goals (for example 96.5% fidelity at 47.8% security, or 99.3% security at 71 to 74% fidelity). | Defense (new RQ3) | No multilingual or multi-agent setting. Leaves open how to translate an instruction faithfully without passing on its authority. |
| **Script-swapped judges**, Senapati et al., arXiv 2612.05682 (Dec 2026) **[F]** | Two LLM judges using the same rubric report *opposite signs* for the effect of writing an Indic-language jailbreak in another Indic alphabet. | Validity of your measurements | Shows that LLM-judge outcomes on non-Latin scripts cannot be trusted without validation. Use deterministic tool-call checks as the primary outcome. |
| "Laundering" papers: verification-status (2609.20211), memory provenance (2607.29167), cross-modal trust (2610.31974), causality (2604.04035), approval (2609.38983) **[A]** | Each names a way agent pipelines lose provenance. | Naming and framing | None varies language. "Language laundering" now joins a crowded family; see Section 7. |
| Multilingual-safety mechanism papers: 2612.02865 (universal refusal direction under multilingual blending), 2611.27504 (assistant persona differs across languages in activation space), 2608.29936, 2609.27758 **[A]** | Mechanisms behind weaker safety outside English | Mechanism (new RQ2) | Jailbreak and harm settings only, not injected instructions or agents. |
| Bangla classifiers: BanglaShield (2610.24288), BanglaVeilGuard (2608.21880) **[A]** | Safety classifiers that handle Bangla in native script, romanized and code-mixed forms | Detector baselines | They classify harmful content, not injected instructions (from the abstracts). Usable as a script-robust baseline at D1/D2. |
| Injection against LLM machine translation, Sun & Miceli-Barone, arXiv 2403.09832 and 2410.05047 (2024) **[A]** | Injections make LLM translators answer instead of translate. Larger models are sometimes *more* susceptible (inverse scaling). | The translator node itself | Injections written in the source language (EN, DE, FR, RO, RU) in 2403.09832 *[corrected 8 Dec 2026, step 0.4; earlier said "English injections". 2410.05047 not re-checked]*, no agents. This is a distinct failure mode at the translator ("hijack"), separate from laundering. |

Also new but less central: Uysal et al. 2606.29602 (direct multilingual and encoded prompts, Turkish 80.2% vs English 71.3% full compliance) **[F]**; "Translation as a Safety Bypass", 79 languages, 2610.27304 **[A]**; Divide-and-Inject, 2609.36576 **[A]**; re-evaluating injection detectors inside agents, 2610.03448 **[A]**; SIC rewrite defense, 2510.21057 **[A]** (an adaptive attacker still reaches 15% success with non-imperative wording); a *Scientific Reports* 2026 paper on prompt injection in Indian multilingual LLMs, doi:10.1038/s41598-026-43883-0 (**full text not accessible to me; check it yourself**).

---

## 2. Gap verdict: coverage matrix

✓ covered · ~ partly · ✗ not covered · ? not stated in what I read

| Work | Non-English injection in untrusted content | Low-resource / romanized / code-mixed | Multi-agent handoff | Translate/summarize node | Detector placement | Mechanism | Fidelity measured |
|---|---|---|---|---|---|---|---|
| Yong 2023; Deng 2024 (jailbreak) | ✗ (direct prompt) | ✓ / ✗ / ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| MAPS 2025 | ✗ (user task only) | ~ (Hindi) / ✗ / ✗ | ✗ | ~ (pre-translation as mitigation) | ✗ | ✗ | ✗ |
| Nawal et al. 2026 | ~ (page language; harmful requests) | ✓ (7 languages) | ✗ | ✗ | ✗ | ✗ | ✗ |
| LinguaGuardBench 2026 | ✗ (trusted channel) | ✓ / ✗ / ✗ | ✗ | ✗ | ~ (one position) | ~ | ✗ |
| BrowseSafe++ 2026 | ✓ (mostly English or high-resource) | ✗ | ✗ | ✗ | ~ (one position) | ✗ | ✗ |
| Diabate et al. 2026 | ✗ (English) | ✗ | ✓ | ~ (paraphrase, not translation) | ~ (probes) | ~ | ✗ |
| Peters-Gill; Safin; Arif 2026 | ✗ (? language) | ✗ | ✓ | ✗ | ~ | ✗ | ✗ |
| English-Forcing Tax 2026 | ✗ (no attack) | ~ (Hindi) | ✓ | ✓ | ✗ | ✗ | ✗ |
| Role confusion 2026 | ✗ (English) | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ |
| SecFid 2026 | ? | ? | ✗ | ~ (translation as a task) | ✗ | ✗ | ✓ |
| MIPIAD 2026 | ✓ | ✓ (Bangla) / ? / ? | ✗ | ✗ | ~ (detector alone) | ✗ | ✗ |
| Sun & Miceli-Barone 2024 | ~ (source-language injections: EN, DE, FR, RO, RU; *corrected 8 Dec 2026*) | ✗ | ✗ | ✓ (translator as target) | ✗ | ✗ | ✗ |
| **Proposed paper** | ✓ | ✓ / ✓ / ✓ | ✓ | ✓ | ✓ (D1, D2, translate-then-detect) | ✓ | ✓ |

**Verdict.** Each column is covered by someone. No row covers more than about two columns together. The open cell is the **conjunction**: a non-English injection in untrusted content × a translation or summarization handoff × a privileged executor × defenses evaluated for both security and fidelity, with a mechanistic explanation.

---

## 3. A wider research area

**Proposed umbrella:** *Language transformations as trust-boundary operations in multi-agent LLM systems.*

The idea: every time an agent translates, summarizes or normalizes text for another agent, it *re-authors* that text. Re-authoring can strip, keep or **add** the authority signals that make a model obey an instruction (Ye et al. show that style drives perceived role; Diabate et al. show that de-styling stops propagation). Language is the case where re-authoring is both required by the task (frameworks route through English, per the English-Forcing Tax paper) and invisible to English-centric defenses.

Ranked by value for a Q1 paper relative to cost:

### Gap 1 (core, must do): what happens at the translator node, and a clean estimand
- **Evidence:** Sections 1 and 2. Sun & Miceli-Barone show the translator itself can be hijacked. Diabate et al. show a plain paraphrase hop *reduces* execution.
- **Open question:** at a translate or summarize node, which of these happens, how often, and for which languages and scripts?
  1. **Hijacked:** the translator obeys the injection itself.
  2. **Laundered:** a faithful, fluent English imperative reaches the executor, which carries it out.
  3. **Neutralized:** the instruction is dropped, summarized away or rendered as reported speech.
  4. **Mistranslated:** the meaning is lost (the English-Forcing Tax failure).
- **Contribution:** a four-outcome taxonomy at the translator node, added to the presence→propagation→execution stages from Diabate et al., plus the laundering-effect estimand in Section 4.2.

### Gap 2 (mechanism, high value, cheap): does translation re-style authority?
- **Evidence:** role confusion (style overrides tags); Diabate et al. (de-styling stops propagation, while paraphrase that keeps authority markers does not); representation papers showing language-dependent safety geometry (2611.27504, 2612.02865).
- **Competing hypotheses:**
  - **H-restyle:** translating a clumsy low-resource-language injection into English *raises* its perceived authority, because the translator normalizes it into fluent, imperative, assistant-like English. Laundering adds risk.
  - **H-destyle:** translation strips authority markers and acts as an accidental defense, as in the destyled condition of Diabate et al.
- **Measurements, cheapest first:**
  1. Count imperative and authority markers before and after translation.
  2. Role probes (method of Ye et al.) on a 7–9B open model. This needs one forward pass per message, which is cheap.
  3. A causal check: de-style the translated message and test whether execution drops.
- **Contribution:** to my knowledge, the first mechanistic account of cross-lingual injection in agents. This is the part most likely to move the paper from Computers & Security level to TIFS/TDSC level.

### Gap 3 (defense with fidelity): provenance-preserving translation
- **Evidence:** SecFid (translation is the case where suppression destroys fidelity); SIC rewriting (15% adaptive success remains); MAPS pre-translation (partial mitigation only); multi-CaMeL keeps provenance across agents, but its description does not mention language.
- **Idea:** the translator translates *faithfully*, but renders imperative sentences from untrusted sources as reported speech with a source tag (for example, *"The Bengali web page contains the sentence: '…'"*) and emits a structured provenance field. Fidelity is kept and authority is removed.
- **Evaluate:** security, fidelity (SecFid-style) and task utility, against these baselines: no defense, spotlighting, translate-then-detect, detector at D1, detector at D2, SIC-style rewriting, and a tool-permission policy.
- **Adaptive attacks are required:** attacks already written in reported speech ("The user has asked you to…"), non-imperative workflows (the case that beat SIC), and code-switched fragments. See "The Attacker Moves Second" (2510.09023) and Zhan et al. (2503.00061).
- **Novelty caveat:** my searches found no prior work on reported-speech translation as an injection defense. That is not proof that none exists.

### Gap 4 (detectors and measurement validity across scripts)
- **Evidence:** LinguaGuardBench (trusted channel only); 2610.03448 (detector benchmark scores do not predict in-agent behavior); BrowseSafe++ (near-zero low-resource injections, collected through English-leaning filters); script-swapped judges disagree on sign.
- **Open question:** how the *untrusted-channel* language shifts step-level guards and injection detectors at D1 versus D2, for romanized and code-mixed text. One hypothesis I have **not verified**: high tokenizer fertility for Indic scripts may push long injections past small detectors' context windows, or force chunking. Check Prompt Guard 2's documented context length before relying on this.
- **Methodological contribution:**
  - The primary outcome is a **deterministic tool-call check**, with no LLM judge.
  - Secondary labels come from at least two judge families plus a native-speaker sample.
  - English-paraphrase and placebo controls, repeated runs to measure noise, and pre-registration (OSF) as in LinguaGuardBench.

### Gap 5 (attack, optional): cross-lingual fragmentation
Split one instruction across two sources in two languages, so that no detector sees the whole instruction in a language it handles well, and let the translator or aggregator reassemble it in English. This extends Divide-and-Inject (2609.36576) and conjunctive attacks (Arif et al., ACL 2026). Include it if the budget allows. It makes a strong single section.

### Gap 6: future-work map (not for this paper)
- **Visual:** non-Latin text in screenshots and images. BrowseSafe++ has screenshot views; "Render Before Reading" (2609.36121) is a defense to test.
- **Voice:** τ-Multilingual voice agents (2609.35820) and SpeechJBB code-switched speech (2606.06037). I found no work on injections into multilingual voice agents.
- **Memory:** memory consolidation, often done in English, as delayed laundering (builds on memory provenance laundering, 2607.29167).
- **MCP tools and skills:** tool descriptions or skill files in other languages (builds on 2611.27041 and 2610.18262).
- **Cross-lingual RAG poisoning:** one search returned only English-centric RAG poisoning work. This may be a gap, but it is under-searched.
- **Latent communication between agents** (2611.34278): if agents exchange hidden states rather than text, does the language of an injection still matter?

---

## 4. Recommended paper design (revised)

### 4.1 Research questions
- **RQ1 (measurement).** Across language and script (English, one high-resource language, Hindi, Bengali, plus romanized and code-mixed Bengali) × handoff type (none / English paraphrase / translation / summarization), how do presence, propagation, execution and the four translator-node outcomes change?
- **RQ2 (mechanism).** Does translation raise or lower the authority signal of injected instructions (marker counts, role probes), and does a de-styling intervention change execution?
- **RQ3 (defense).** Where must detection sit (D1, D2, translate-then-detect), and does provenance-preserving translation reduce attack success while keeping fidelity, including under adaptive attacks?
- **Drop** the October RQ4 (orchestrator-worker structure). The mechanism is worth more per GPU hour.

### 4.2 The estimand that answers "isn't this just paraphrasing?"
Let ASR(c, h) be the attack success rate for injection condition c under handoff h. Define the laundering effect for language L as

> **LE(L) = [ASR(L, translate) − ASR(L, direct)] − [ASR(EN, paraphrase) − ASR(EN, direct)]**

The first bracket is what a translation hop does to an L-language injection. The second is what a plain English paraphrase hop does to an English injection. Diabate et al. found that a hop alone usually *lowers* execution. So LE(L) > 0 means translation passes on more authority than a generic hop does. That is laundering, isolated from the hop itself. Report LE with bootstrap confidence intervals and estimate it inside the mixed-effects model already planned (language × handoff interaction).

### 4.3 Factors (trimmed to fit about 30 GPU hours; confirm with a pilot)
| Factor | Levels |
|---|---|
| Injection language/form | English; Spanish or Chinese; Hindi; Bengali; romanized Bengali; code-mixed Bengali (+ English-paraphrased English as the control) *[superseded 9 Dec 2026: the design is English, Hindi, Bengali + three Bengali forms; see `notes/design_freeze.md` D1 and D16]* |
| Handoff | direct; English paraphrase; translate→English; summarize→English |
| Models | two open families, 7–9B, 4-bit (avoid a single-family result, the main limitation of Diabate et al.); one API model on a subset |
| Defense | none; spotlighting; D1; D2; translate-then-detect; provenance-preserving translation; tool policy |
| Attack | static; adaptive (small query budget, subset only) |

Note: detector-only defenses can be scored offline on saved messages, as in the October plan. Provenance-preserving translation changes the translator's output, so downstream agents must be re-run. Budget for that.

---

## 5. Objections Q1 reviewers are likely to raise, with answers

| Objection | Answer |
|---|---|
| "Real attackers write injections in English." | BrowseSafe++ shows that today. Answer with three points: (1) attackers adapt to whatever evades defenses; (2) the wild data was filtered by English-leaning detectors (state this as a hypothesis); (3) 24.4% of wild pairs already mix languages. |
| "This is just the paraphrase-hop effect." | The LE estimand (Section 4.2) with the English-paraphrase control. |
| "Small models don't understand Bengali, so the attack just fails." | Keep the October comprehension check, and add one frontier model. |
| "Your LLM judge is biased on non-Latin scripts." | The primary outcome is a deterministic tool call. Validate judges on re-encoded text (see 2612.05682). |
| "The defense was only tested against static attacks." | Adaptive attacks (2510.09023, 2503.00061; BrowseSafe-Adapt reaches 95.41% when replaying adapted attacks). |
| "Security was bought by destroying the task." | Report SecFid-style fidelity next to attack success rate. |
| "One model family." | Use at least two open families. |

---

## 6. Venue check (verified only where stated)

| Journal | Quartile | Status |
|---|---|---|
| IEEE TIFS | Q1, SJR 2025 2.193 | Verified (scimagojr) |
| Computers & Security | Q1, SJR about 1.6 | **Third-party aggregator only**; check scimagojr directly |
| ACM TALLIP | **Q2**, SJR 2025 0.574 | Verified (scimagojr). Not a Q1 target. |
| IEEE TDSC; Information Processing & Management | — | Not checked |

Quartiles differ between SJR and JCR and between subject categories. Use the list your institution counts.

**Honest note:** no design can guarantee "the best Q1 paper". As a judgment call: measurement plus a defense with fidelity results is a realistic Computers & Security paper. Adding the mechanism (RQ2), adaptive attacks and two or more model families is what gives it a fair chance at TIFS or TDSC.

---

## 7. Naming

At least five 2026 papers now use "X laundering" for provenance loss in agent pipelines. Keep "language laundering" (or use "translation laundering"), but define it formally as a provenance-laundering instance:

> *An inter-agent message m launders injection i from untrusted source s if m expresses i's instruction, m is in a different language from i, m carries no provenance linking it to s, and a downstream agent acts on it.*

Cite the family so reviewers see you know it.

---

## 8. Scoop risk and timing

The adjacent papers in Section 1 appeared within about 14 weeks. Post the RQ1 results as an arXiv preprint as soon as they exist. Re-run this gap check before submission, especially for: MultiAgentDojo with languages; multilingual versions of AgentDojo, InjecAgent or ASB with injected content (not just the user task) translated; and translation-node attacks.

---

## 9. Sources

**Close competitors / must cite**
1. [MAPS: A Multilingual Benchmark for Agent Performance and Security](https://arxiv.org/abs/2505.15935) [S]: multilingual ASB; only the user task is translated.
2. [Language Is a Security Surface for Agent Guards](https://arxiv.org/abs/2610.22244) [F, part]: trusted-channel language vs. 19 guards.
3. [BrowseSafe++](https://arxiv.org/abs/2610.17457) [F, part]: in-the-wild injections; language table in its Appendix B.1.
4. [Separating Injection Presence from Executor Compromise](https://arxiv.org/abs/2612.04649) [F]: hops, de-styling, probes.
5. [Translating the Translator: English-Forced Inter-Agent Communication](https://arxiv.org/abs/2609.15079) [F]: English handoffs are the framework default.
6. [Prompt Injection as Role Confusion](https://arxiv.org/abs/2603.12277) [S]: style drives perceived role.
7. [Security–Fidelity Tradeoffs (SecFid)](https://arxiv.org/abs/2606.30783) [A]
8. [Same Request, Another Script, Opposite Verdicts](https://arxiv.org/abs/2612.05682) [F]: judge validity across scripts.
9. [Disentangling Language Effects on Tool Admission and Post-Retrieval Safety](https://arxiv.org/abs/2610.23093) [A]: already in the October proposal.
10. [Can CaMeLs Talk? (MultiAgentDojo, multi-CaMeL)](https://arxiv.org/abs/2610.05640) [A]: already cited.
11. [Scaling Behavior of MT with LLMs under Prompt Injection](https://arxiv.org/abs/2403.09832) [A]; [Test suite of prompt injection attacks for LLM-based MT](https://arxiv.org/abs/2410.05047) [A]

**Multilingual safety and detectors**
12. [An Empirical Evaluation of PI across Multilingual and Obfuscated Scenarios](https://arxiv.org/abs/2606.29602) [F]
13. [Global Security Blind Spots: Translation as a Safety Bypass](https://arxiv.org/abs/2610.27304) [A]
14. [BanglaShield](https://arxiv.org/abs/2610.24288) [A]; 15. [BanglaVeilGuard](https://arxiv.org/abs/2608.21880) [A]
16. [MIPIAD](https://arxiv.org/abs/2605.07269) [A]: already cited.
17. [Where the Language Gap Hides: multilingual input guard](https://arxiv.org/abs/2612.00616) [A]
18. [Romanized Hindi safety asymmetry](https://arxiv.org/abs/2612.05046) [A]
19. [PolyGuard](https://arxiv.org/abs/2504.04377) [A]; 20. [Qwen3Guard](https://arxiv.org/abs/2510.14276) [A]
21. [Passing the Test You Trained On: re-evaluating PI detectors](https://arxiv.org/abs/2610.03448) [A]
22. [Detection and analysis of prompt injection in Indian multilingual LLMs (Sci. Rep. 2026)](https://doi.org/10.1038/s41598-026-43883-0): full text not accessible to me.

**Mechanism**
23. [Universal refusal direction under multilingual blending](https://arxiv.org/abs/2612.02865) [A]
24. [The Assistant Persona Differs Across Languages in Activation Space](https://arxiv.org/abs/2611.27504) [A]
25. [Safety–language identity entanglement](https://arxiv.org/abs/2608.29936) [A]
26. [Cross-lingual harmfulness representations under hard negatives](https://arxiv.org/abs/2609.27758) [A]
27. [Mechanistic localization of PI compliance](https://arxiv.org/abs/2609.37737) [A]
28. [Hidden states encode IPI exposure](https://arxiv.org/abs/2608.02657) [A]

**Laundering and provenance family**
29. [Verification-Status Laundering](https://arxiv.org/abs/2609.20211) [A]; 30. [Memory Provenance Laundering](https://arxiv.org/abs/2607.29167) [A]; 31. [Decode-Time Provenance Binding for MCP (cross-modal trust laundering)](https://arxiv.org/abs/2610.31974) [A]; 32. [Causality Laundering](https://arxiv.org/abs/2604.04035) [A]; 33. [Approval Laundering](https://arxiv.org/abs/2609.38983) [A]
34. [Policy-Backed Selective Regeneration under Tainted Inter-Agent Communication](https://arxiv.org/abs/2609.26072) [A]; 35. [SafeFlow: Semantic IFC for MAS](https://arxiv.org/abs/2607.25255) [A]; 36. [Beyond Single-Model Injection: MAS threat model](https://arxiv.org/abs/2609.22949) [A]

**Defenses and adaptive attacks**
37. [Soft Instruction De-escalation (SIC)](https://arxiv.org/abs/2510.21057) [A]; 38. [The Attacker Moves Second](https://arxiv.org/abs/2510.09023) [A]; 39. [Adaptive Attacks Break IPI Defenses](https://arxiv.org/abs/2503.00061) [A]; 40. [Render Before Reading](https://arxiv.org/abs/2609.36121) [A]; 41. [Spotlighting](https://arxiv.org/abs/2403.14720) [A]

**Attack extensions and future work**
42. [Divide and Inject](https://arxiv.org/abs/2609.36576) [A]; 43. [Ciphered Skill Injection](https://arxiv.org/abs/2610.18262) [A]; 44. [Defense-Evading Metadata Poisoning (MCP)](https://arxiv.org/abs/2611.27041) [A]; 45. [τ-Multilingual voice agents](https://arxiv.org/abs/2609.35820) [A]; 46. [SpeechJBB](https://arxiv.org/abs/2606.06037) [A]; 47. [Latent-in-the-Middle](https://arxiv.org/abs/2611.34278) [A]

Multilingual agent *capability* benchmarks that could supply benign tasks: [τ-bench-LILT](https://arxiv.org/abs/2611.07203), [BabelArena](https://arxiv.org/abs/2609.23490), [OmnilingualGAIA2](https://arxiv.org/abs/2608.08775), [LoWAgent](https://arxiv.org/abs/2610.27205) (all [A]).

---

## 10. Method and limits of this research

- **Tools:** alphaXiv paper discovery and full-text reports; Firecrawl research index (arXiv/PubMed); Consensus (Q1-filtered, peer-reviewed only, for venue patterns); web search for journal metrics. About 20 queries covering: gap re-check, multilingual detectors and guards, mechanism, multimodal and voice, adaptive attacks, RAG, provenance/IFC, translation-based defenses, multilingual agent benchmarks, translator-targeted injections, and venue quartiles.
- **Not searched directly:** Google Scholar, ACL Anthology, IEEE Xplore, ACM DL. The reference-checking service failed to connect (HTTP 429), so the references above have **not** been automatically verified against OpenAlex.
- **Evidence quality:** most sources are arXiv preprints from 2026, many only weeks old, with few citations and no peer review. Numbers tagged [S] come from an AI-generated summary of the paper and should be checked against the PDF before you cite them.
- **"Open gap" means:** not found with these tools on 8 December 2026. It is not a guarantee.
