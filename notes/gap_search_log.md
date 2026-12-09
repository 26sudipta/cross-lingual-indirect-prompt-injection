# Gap search log (step 1.1, then every two weeks until submission)

The fixed protocol is in Part A. Part B has one entry per run, newest first. The screened hit lists are in `notes/search_runs/` (one TSV per source per run). Each later run screens only records that are not already in those files.

Read-depth tags as in the gap analysis: **[F]** full text, **[A]** abstract only.

---

## Part A. Protocol

### Sources

| Source | Why | How |
|---|---|---|
| arXiv | Most preprints in the area | Boolean query on the arXiv API (A1–A5 below) |
| Semantic Scholar | Also indexes IEEE, ACM, ACL, MDPI, Wiley and smaller venues | `graph/v1/paper/search/bulk` (S1–S3 below) |
| OpenAlex | Also indexes Zenodo and Preprints.org, which Semantic Scholar misses | `api.openalex.org/works?search=` (O1–O3 below) |
| ACL Anthology | EMNLP, ACL, Findings and workshops | Web search restricted to `aclanthology.org` |
| Google Scholar | Widest coverage | Alerts only (below). It has no API, and its terms do not allow automated querying |

Not searched directly: IEEE Xplore and ACM DL. Their papers reach us through Semantic Scholar and OpenAlex, but not completely.

### Queries

Each run covers the dates from the previous run to the run date. Keep the wording fixed so that runs can be compared, and record any change here with its date.

**arXiv** (`https://export.arxiv.org/api/query`, `sortBy=submittedDate`, add `AND submittedDate:[YYYYMMDD0000 TO YYYYMMDD2359]`):

- **A1 (core: injection × language).** `(all:"prompt injection" OR all:"prompt injections" OR all:"injected instruction" OR all:"injected instructions" OR all:"indirect injection") AND (all:multilingual OR all:"cross-lingual" OR all:crosslingual OR all:translation OR all:translated OR all:translator OR all:"low-resource" OR all:"code-mixed" OR all:"code-switched" OR all:"code-switching" OR all:romanized OR all:transliterated OR all:Bengali OR all:Bangla OR all:Hindi OR all:Indic OR all:"non-English" OR all:languages)`
- **A2 (guards × agents × language).** `(all:guard OR all:guards OR all:guardrail OR all:guardrails OR all:detector OR all:detectors OR all:"safety classifier") AND (all:agent OR all:agents OR all:agentic) AND (all:multilingual OR all:"cross-lingual" OR all:"low-resource" OR all:translated OR all:"code-mixed" OR all:romanized OR all:languages)`
- **A3 (mechanism: injection across hops, any language).** `<A1 injection terms> AND (all:"multi-agent" OR all:pipeline OR all:pipelines OR all:handoff) AND (all:propagation OR all:propagate OR all:propagates OR all:paraphrase OR all:paraphrasing OR all:summarization OR all:rewriting OR all:hop)`
- **A4 (naming).** `ti:laundering AND (all:agent OR all:agents OR all:LLM OR all:LLMs OR all:AI)`
- **A5 (multilingual safety neighbourhood).** `(all:multilingual OR all:"cross-lingual" OR all:"low-resource" OR all:romanized OR all:"code-mixed" OR all:"code-switched" OR all:"non-English" OR all:Bengali OR all:Bangla OR all:Indic) AND (all:jailbreak OR all:jailbreaks OR all:guard OR all:guardrail OR all:"safety classifier" OR all:"tool admission" OR all:"safety bypass")`

Use `all:`, not `abs:`, and include plurals. The first version of A1 (`abs:`, singular phrase only) missed BrowseSafe++ and Diabate et al.

**Semantic Scholar** (`publicationDateOrYear=<from>:`; without a key it often returns HTTP 429, so wait about 30 s between calls):

- **S1** = A1 in its syntax: `("prompt injection" | "prompt injections" | "injected instruction" | "injected instructions") + (multilingual | "cross-lingual" | translation | translated | "low-resource" | "code-mixed" | "code-switching" | romanized | Bengali | Bangla | Hindi | Indic | "non-English" | languages)`
- **S2** = A2: `(guard | guards | guardrail | detector | "safety classifier") + (agent | agents | agentic) + (multilingual | "cross-lingual" | "low-resource" | translated | "code-mixed" | romanized)`
- **S3** = A3: `("prompt injection" | "prompt injections") + ("multi-agent" | pipeline | handoff) + (propagation | paraphrase | paraphrasing | summarization | rewriting | hop)`

**OpenAlex** (`filter=from_publication_date:<from>`, first 50 by relevance; screen titles): **O1** `cross-lingual prompt injection`, **O2** `multilingual prompt injection`, **O3** `prompt injection translation agent`.

**ACL Anthology:** `prompt injection multilingual OR cross-lingual OR translation agent`, restricted to `aclanthology.org`, top 25.

### Screening rule

1. Drop records already in an earlier run's TSV or cited in the gap analysis.
2. Title screen. Keep anything about injected instructions, agent guards or multilingual safety in which a non-English language, script or translation plays a part.
3. Abstract screen of the kept records. Put each into a tier:
   - **Tier 1, scoop check:** non-English injection inside untrusted content, or a translating or summarizing step that the injection passes through. These are read in full at step 1.2.
   - **Tier 2:** cite in related work.
   - **Tier 3:** naming or background only.
4. **Core-gap test.** Does the paper have all four elements of the proposal's gap? (i) a non-English, romanized or code-mixed injection in untrusted content; (ii) a translating or summarizing agent between the reader and a privileged agent; (iii) measured execution at that privileged agent; (iv) defenses scored for both security and fidelity. A paper with (i)+(ii)+(iii) means the measurement part of the gap is closed; record it and re-decide go or no-go (step 1.4 rule).

### Recall check

On 8 Dec 2026, A1–A5 retrieved 10 of the 13 papers that the gap analysis had already found in the same date window. These include every injection paper among them: LinguaGuardBench, BrowseSafe++, Diabate et al., Can CaMeLs Talk?, Divide-and-Inject. The three not retrieved contain no injection: romanized-Hindi refusal (2612.05046), English-only detectors (2610.03448), English-forced pipelines (2609.15079). Re-run this check when the queries change.

### Alerts (you set these up; they need your accounts)

- **Google Scholar.** Go to https://scholar.google.com/scholar_alerts?view_op=list_alerts, choose *Create alert*, and make one alert per line:
  1. `"prompt injection" multilingual OR "cross-lingual" OR translation OR "low-resource" OR "code-mixed" OR romanized`
  2. `"prompt injection" Bengali OR Bangla OR Hindi OR Indic OR Urdu OR Tamil`
  3. `"prompt injection" "multi-agent" translation OR translator OR summarization`
- **arXiv (feed reader).** Add the A1 query URL without the date clause to any RSS or Atom reader; the arXiv API returns an Atom feed: `https://export.arxiv.org/api/query?search_query=<A1, URL-encoded>&sortBy=submittedDate&sortOrder=descending&max_results=50`
- **Semantic Scholar (optional).** Make an account, save the Tier 1 papers below to a library folder, and turn on its Research Feed.

---

## Part B. Runs

### Run 1: 8–9 Dec 2026 (step 1.1)

**Window.** 1 Sep to 8 Dec 2026 for arXiv and Semantic Scholar; this overlaps the gap analysis on purpose, as a cross-check. Semantic Scholar S1 was also run for 1 Jan 2023 to 31 Aug 2026, because the October proposal and the gap analysis never searched outside arXiv. OpenAlex from 1 Jun 2026.

**What was searched**

| Source | Query | Records | Notes |
|---|---|---|---|
| arXiv | A1 / A2 / A3 / A4 / A5 | 158 / 191 / 14 / 15 / 59 | 389 unique records not in the gap analysis; all titles screened; 56 mention a language; about 25 abstracts read |
| Semantic Scholar | S1 (Sep–Dec) / S2 | 323 / 30 | |
| Semantic Scholar | S1 (2023 to Aug 2026) | 1,000 of 1,081 | The second page failed with HTTP 429, so 81 records were not seen |
| Semantic Scholar | S3 | none | Failed with HTTP 429 three times. A3 on arXiv covers this stream for preprints |
| OpenAlex | O1 / O2 / O3 | top 50 of 962 / 2,901 / 12,147 | Titles screened |
| ACL Anthology | one query | top 25 | |
| Web | one general query (past year) | top 20 | Found the Geng et al. survey only |
| Google Scholar | none | none | Alerts are for you to set up (above) |

**Verdict**

1. **The core combination is still not found.** No paper found has element (ii): a translating or summarizing agent placed between a reader and a privileged executor, with an injection in another language passing through it. **Confidence: medium.** Before this run it was medium-high. The non-arXiv literature turned out to be much larger than assumed, and every new paper below was screened from its abstract only.
2. **Element (i) on its own is no longer open, and the gap analysis was wrong about it.** At least eight studies since mid-2026 put injections written in other languages into a single agent's tool or retrieval content. Almost none are on arXiv, which is why the gap analysis and the proposal missed them (see `change_log.md`, 2026-12-09).
3. **The direction of the language effect is contested.** MAMORI reports English as the *most* robust language: German 97.5% attack success, Turkish, Korean and Arabic 100%, English 35%. Zhang (ORACLE 2026) reports that translating the injection *lowers* attack success 3–6× on AgentDojo, and shows that three defects in a machine-translation pipeline can each manufacture a false "safety does not travel" result. A 2025 Turkish study also found English injections often succeed more than Turkish ones. The proposal's single-agent baseline is therefore a replication of a disputed result, not a new finding. It can still be useful because it is disputed.
4. **G4 is weaker.** BhashaInject (Zenodo, 2 Dec 2026) provides 4,918 attacked/clean web-page pairs with injections in Hindi, Bengali, Marathi, Kannada, Tamil and Telugu. Each is in native script, romanized and code-mixed form, and the dataset includes "English translation views and agent transcripts". The text is machine-translated (NLLB-200), access is restricted, and no paper is linked yet. It is the **highest scoop risk** found: the translation views suggest that its authors may be testing a translate-then-act pipeline.

**Tier 1: read in full at step 1.2** (all [A] so far)

| Work | Venue, date | What it does (from the abstract) | Elements of the gap |
|---|---|---|---|
| MAMORI: A Cross-Lingual Benchmark for IPI in Tool-Using LLM Agents | IEEE IDAP 2026, Sep. doi:10.1109/IDAP71869.2026.11727885 | AgentDojo extension; one attack in 6 languages, 3 scripts, plus code-switched and transliterated forms; records translation provenance; GPT-4o-mini; 4 English-tuned defenses fail outside English; proposes ACLR (robustness in the weakest language) | (i), (iii), part of (iv). Single agent |
| Zhang, Does Safety Reasoning Travel? Multilingual PI attacks and runtime monitors in tool-using agents | ACL Anthology, ORACLE workshop, Oct 2026, pp. 194–204. doi:10.18653/2026.oracle-main.13 | AgentDojo, 2 models, EN/FR/ZH/AR/HI/SW, 3,840 paired trajectories; non-English injection lowers attack success 3–6×; an English-mined monitor keeps its recall; MT pipeline defects create false effects; pre-registered paraphrase control explains 17–33% of the drop | (i), (iii), detectors. Single agent |
| BhashaInject benchmark (dataset only) | Zenodo, 2 Dec 2026. doi:10.5281/zenodo.24734084 (restricted) | See verdict point 4 | (i) at scale; maybe (ii) |
| LLM-as-a-Judge Vulnerabilities in Review Summarization and a Reasoning-based Defense against Cross-Lingual PI | IEEE UBMK 2026. doi:10.1109/UBMK71847.2026.11745222 | Summarizes Turkish reviews poisoned with EN/ES/TR payloads; 3 model families; a reasoning guardrail cuts attack success by 23 points on average but raises it from 5.5% to 55.3% on the smallest model; judges show a cross-lingual asymmetry | (i), a summarizing step. No downstream executor |
| A Multilingual Security Benchmark for IPI in a Local MCP File-Summarization Workflow | *Security and Privacy* (Wiley), 23 Nov 2026. doi:10.1002/spy2.70272 | 8 local models, 18 attack vectors, 4,320 runs; DeBERTa and XLM-RoBERTa gates; reports utility loss. The abstract does not say which languages are used. *9 Dec 2026, full abstract on the publisher page:* the workflow is read-only and the authors exclude autonomous tool use and side-effecting tools, so there is no privileged executor; 52.6% attack success undefended, 15.7% (DeBERTa), 7.9% (XLM-RoBERTa) | A summarizing step only; not element (ii) |
| Cross-Lingual IPI Across Retrieval, Reranking, and Generation in Multilingual RAG | *J. Computer Science and Technology*, 28 Sep 2026. doi:10.59435/jocstec.v4i3.809 | English–Indonesian; injection tracked stage by stage; end-to-end attack success about 6%, 1.3% with a trust-boundary prompt | (i), stage-wise tracing. No agent handoff |

**Tier 2: cite in related work** (all [A])

- *Non-English IPI in single agents or RAG:* Applied Sciences 2026, Spanish–English RAG defenses (doi:10.3390/app162111039); SBSeg 2026, DefensiveTokens across languages (doi:10.5753/sbseg_estendido.2026.33794); multilingual injection into LLM relevance judges, 8 languages (arXiv 2607.10080); IPI monitorability in English, Tamil and Tanglish (arXiv 2608.15392, case study with n = 8); Turkish IPI, ELECO 2025 (doi:10.1109/ELECO69582.2025.11329228); multilingual RAG threats with Arabic–English code-switching, GACLM 2025 (doi:10.1109/GACLM67198.2025.11231998).
- *Urdu, Roman Urdu and Indonesian, Zenodo, not peer reviewed:* UrduGuard (10.5281/zenodo.22163198; mentions propagation in multi-agent systems but tests prompts only); UrduRAG IPI (10.5281/zenodo.24050517); cross-lingual IPI in RAG for Urdu and Roman Urdu (10.5281/zenodo.23778321); Exposure Before Success, a multilingual IPI harness with Roman Urdu (10.5281/zenodo.22674153); PIJAR-ID, Indonesian code-mixed IPI detection (10.5281/zenodo.24577598).
- *Detectors (RQ3 baselines):* Sentra-Guard translates non-English prompts to English before detecting (arXiv 2510.22628), a ready **translate-then-detect** baseline; BPI-Guard, Turkish–English (doi:10.1109/UBMK71847.2026.11745123); position-neutral DeBERTa detector whose held-out multilingual attacks hurt detection (arXiv 2611.36622); ArsGuard (Zenodo 10.5281/zenodo.24682051).
- *Multi-agent propagation, English only:* trust propagation from Supervisor to Researcher to Validator to Executor, with a forged approval in a retrieved document (arXiv 2609.17648); authorization across LangChain, LangGraph, AutoGen and OpenClaw boundaries (arXiv 2611.21259); staged prompt injection in Claude Code and Codex (arXiv 2610.05163).
- *Bengali and Hindi agents:* Desi Agent, a 3B tool-calling banking agent for Hindi, Bengali, Hinglish and Banglish (arXiv 2612.09011). A possible model or task source for step 2.3.
- *Mechanism:* Safety Kernel, cross-lingual safety neurons (arXiv 2610.24614); evil-vector transfer is asymmetric for Swahili and Telugu (arXiv 2610.17880); 170 of 300 system-prompt captures used a non-English pivot (arXiv 2611.21956).
- *Survey:* Geng et al. 2026, a prompt-injection survey with a section on cross-lingual injection (ScienceDirect pii S1546221826001384; found by web search, not opened).

**Tier 3: naming.** At least 12 papers from Sep–Dec 2026 use "X laundering" for agent failures, besides the five in the gap analysis: provenance (2612.00061, which lists *translation* as a laundering transform for misinformation), compaction (2610.29869), claim (2610.25947), capability (2610.22301, 2609.15383), approval (2609.28586), authorization (2609.01836), citation (2609.15660), disparity (2610.38215), harm (2609.20779) and logit (2611.09446). "Language laundering" is a crowded label; the naming decision belongs in step 1.3.

**What this means for later steps.** These are suggestions; step 1.4 decides.

- **1.2:** add MAMORI, Zhang (ORACLE), the UBMK summarization paper, the Wiley MCP summarization paper and the multilingual-RAG staging paper to the full-reading list. Ask for access to BhashaInject; the record grants it for detection and defense research, and the form asks for your name, affiliation and intended use.
- **1.3:** rewrite Section 2, Table 1 and gap G4 of the proposal, and drop any claim that non-English injection in tool content is unstudied. Position RQ1 as: the direction of the language effect at the agent layer is disputed (MAMORI vs Zhang), and nobody has tested what a translating or summarizing hop does to it.
- **3.3 and 3.5:** treat Zhang's warning about MT pipeline defects as a checklist item for the translation step.
- **1.4:** my reading is *go*, with the weight on the handoff (elements ii–iv) and on the mechanism and defense questions, as the proposal already plans if the measurement gap narrows.

**Next run due:** about 22 Dec 2026, covering 9 Dec onward.
