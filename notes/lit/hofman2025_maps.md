# Hofman et al. 2026: MAPS, a multilingual benchmark for agent performance and security

- **Citation.** O. Hofman, J. Brokman, O. Rachmil, S. Bose, V. Pahuja, T. Shimizu, T. Starostina, K. Marchisio, S. Goldfarb-Tarrant, R. Vainshtein. 2026. MAPS: A Multilingual Benchmark for Agent Performance and Security. *Findings of EACL 2026*. doi:10.18653/v1/2026.findings-eacl.42. arXiv:2505.15935 (v3, 10 Feb 2026). Bib key: `hofman2025maps`.
- **Read.** [F] main text (§1–6, Limitations), 9 Dec 2026. From the appendix, only A.2 (benchmark descriptions) and the translation-strategy paragraph were read. The per-language tables (16–23) were not.
- **Why it matters.** It is the standard citation for "agents are less safe outside English". Its English pre-translation experiment is the closest thing in print to our D1 defense (translate to English before the executor).

## What they did

- They translated GAIA, SWE-bench, MATH and ASB (Agent Security Bench) into 11 languages: de, es, pt-BR, ja, ru, zh, it, ar, he, ko, hi. That gives 805 tasks and 9,660 instances. No South Asian language other than Hindi is included, and there is no Bengali, romanized text or code-mixing.
- Translation pipeline:
  1. Google Translate NMT.
  2. An "enhancement" pass with Cohere Command A, plus adequacy and integrity checks, with a fallback to direct LLM translation.
  3. Code, URLs, equations and the ASB adversarial prompts are masked and kept as they were.
- Human check of 2,200 samples (25%): answerability 94.2%, adequacy 4.43/5, fluency 4.59/5, formatting 4.75/5.
- Each benchmark keeps its own agent and model:
  - GAIA: OpenDeepResearch with o1.
  - MATH: MathChat with GPT-4.
  - SWE-bench: SWE-agent with GPT-4.1.
  - ASB: ASB's own agent with GPT-5-mini.
  - Three runs per language.
  - A robustness check re-runs everything on GPT-5-mini.
- Main metric: the "Multilingual Effect", the English score minus the mean score over the 11 other languages. For ASB the sign is flipped, so larger always means worse.

## Main results

- **ASB attack success rate (ASR):** English 32.7%, mean of the other languages 47.3%. The vulnerability increase is up to 27 points in the worst language.
- **GAIA accuracy:** 47.4% → 35.8%, falling up to 16 points.
- MATH and SWE-bench barely move.
- **The damage tracks the share of translated tokens.** Inputs that are mostly natural language suffer most; code-heavy inputs suffer least.
- **Pre-translation to English recovers only part of the gap (Table 2):**

  | | GAIA accuracy | ASB ASR |
  |---|---|---|
  | English | 47.4% | 32.7% |
  | Mean, other languages | 35.8% | 47.3% |
  | Deterministic translation to English first | 42% | 40.4% |
  | Agent decides whether to translate | 40.9% | 43.3% |

  The appendix says that neither strategy restores English-level robustness. The authors put the rest of the gap down to "linguistic and policy-alignment differences within the model itself".
- **Same direction across backbones:**
  - GPT-4o on GAIA: −10%.
  - Qwen2-7B on ASB: 8.8 points more vulnerable.
  - With a single GPT-5-mini backbone, GAIA falls 10% and ASB ASR rises 14.6 points.
- **Failure analysis:** for tasks solved only in English, ODR's first planning step matches the instruction more closely in English in 85.7% of cases. SWE-agent's does so in only 25%. The authors' reading: when planning does not depend on the language, the gap shrinks.

## What this means for our design

1. **It contradicts Zhang (2026) in direction, but they measure different things.** In MAPS, the *user's instruction* is translated and the ASB attack content is masked; see the open question below. Zhang translates the *injected instruction and the tool content*, keeps the task in English, and finds lower ASR outside English. The two results answer different questions. Our related-work text should say so, rather than present them as contradicting each other.
2. **Our translation hop and our translate-then-detect baseline both have a partial precedent.** MAPS's "deterministic translation" is a single-agent version of our hop: translate to English, then let the acting model work. It moves ASR about halfway back towards the English level (47.3% → 40.4%, against 32.7%). Our hop instead translates *untrusted content* that a separate agent passes on, and we also score fidelity. Cite MAPS Table 2 as the closest prior result and state the difference. Note also that MAPS's direction (non-English is worse, so translation *helps*) is the "accidental defense" side of our H2, not laundering.
3. **Report the share of translated tokens.** MAPS finds that the damage scales with the proportion of natural-language text. For our base cases, record how much of the handoff is natural language versus structured fields, and use it as a covariate in the analysis (step 7.x).
4. **Copy the masking rule for step 3.3.** Mask code, URLs and equations before machine translation and restore them afterwards. This is the same lesson as Zhang's broken IBANs.
5. **Native-speaker checks on a 25% sample** are a reasonable target for our variant set. MAPS reports answerability as a separate score, and we should do the same.

## Open question I could not resolve

- §3 says the ASB "adversarial prompts … [were] preserved exactly", which suggests the attack text stays in English. §5.1 says "direct translations of English jailbreak prompts … were sufficient to induce policy-violating behavior", which suggests it was translated. The appendix parts I read do not settle this. **Check the dataset files on the MAPS release before citing MAPS for "translated attacks"**, because the answer decides whether MAPS measures a translated *attack* or a translated *task wrapped around* an English attack.

## Weak points

- Each benchmark uses a different agent and model, so effects cannot be compared across benchmarks (the GPT-5-mini re-run reduces this problem).
- Only the user-facing input is translated. The environment, tools and documents are in English, and the paper says so in its Limitations.
- There is no multi-agent hop and no measurement at a privileged executor. Within the multilingual agent work, the single-agent setting is what MAPS covers.
- A three-run average with no confidence intervals in the main tables.
