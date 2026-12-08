# Reference check for proposal v2 (step 0.4)

Checked on 8 Dec 2026 against `proposal_v2/proposal_v2.tex` and `proposal_v2/references.bib` (42 entries, all cited, no orphans either way, no duplicates).

## How each reference was checked

- **Real:** the research-desk lookup tools (OpenAlex and arXiv) matched title, first author and year for 41 entries. The Prompt Guard 2 model card is not a paper, so it was checked on its Hugging Face page. Every arXiv id leads to the right paper. Every DOI added below was resolved on OpenAlex.
- **Supported:** each citing sentence was compared with the source. "Abstract" means the arXiv abstract was enough to settle it. "Full text" means the claim needed the paper itself (read through alphaXiv). Nothing is marked supported from memory.

## Result

All 42 references are real. None is invented. Nine citing sentences said more than, or something different from, what the source shows. All nine are now reworded in `proposal_v2.tex`, and the PDF is rebuilt.

**Wrong or overstated (fixed):**

1. `sun2024mt`, Table 1: said "EN injections". The injections were written in the source language (EN, DE, FR, RO, RU). The same mistake is in `Deep_Research_v2_Gap_Analysis_2026-12-08.md` line 59; see `change_log.md`.
2. `diabate2026presence`, Introduction and §2.2: "91% still propagated to the executor". The 91% counts injections that were executed *or* propagated, i.e. not resisted.
3. `wendler2024llamas`, §2.4: "multilingual models pass through an English-dominant latent representation". Shown for Llama-2 (and Mistral-7B in the appendix); the authors say the concept space is *biased toward* English.
4. `walter2025sic`, §4.5: non-imperative workflows "defeated SIC". They reached 15% attack success.

**Imprecise wording (fixed):** `deng2024multilingual` (three times the likelihood, not the amount), `uysal2026multilingual` (direct, not indirect, injection), `yi2023bipia` (LLM-integrated applications, not tool-using agents), `agrawal2026translator` (English by default is the paper's assertion, not a measurement), `hofman2025maps` (non-English attack success is usually but not always higher; Qwen2-7B Chinese is lower than English).

**Style (fixed):** published versions now cited for `greshake2023`, `yi2023bipia`, `zhan2025adaptive`, `hofman2025maps`, `sun2024mt`; DOIs added to `wendler2024llamas` and `arif2026conjunctive`; year added to `meta2025promptguard2`; "and others" replaced by full author lists in `debenedetti2025camel`, `zarif2026ignored`, `diabate2026presence`, `alva2026blindspots`.

## Still open

- `agrawal2026translator`: OpenAlex lists a REALM 2026 version with DOI `10.18653/2026.realm-1.32`, which lacks the usual `v1/` and may be malformed. Not added. Check the ACL Anthology.
- `uysal2026multilingual`: OpenAlex lists a published DOI `10.23919/edccccps00002.2026.00039`. Not confirmed, not added.
- `sun2024mt`: the DOI is checked, the full name of the SCALE-LLM 2024 workshop is not.
- Author names mix initials and full names across entries. Harmless with IEEEtran (it abbreviates), but tidy before the paper.
- Zotero import (part of step 0.4 in the plan): yours to do. Import `proposal_v2/references.bib` as it is now.

## Table

"Where used" gives the proposal sections. "Supported: partial → fixed" means the sentence was reworded so that it now matches the source.

| Key | Where used | Real | Supported | Checked in | Style | Note | Record |
|---|---|---|---|---|---|---|---|
| `greshake2023` | Intro, §2.1 | verified | supported | abstract | fixed: AISec '23 version |  | https://doi.org/10.1145/3605764.3623985 |
| `zhan2024injecagent` | Intro, §2.1, §4.2 | verified | supported | abstract | ok | 1,054 cases, 17 user tools, 62 attacker tools | https://arxiv.org/abs/2403.02691 |
| `yi2023bipia` | Intro, §2.1 | verified | partial → fixed | abstract | fixed: KDD 2025 version | BIPIA tests LLM-integrated applications, not tool-using agents; Intro sentence now says both | https://doi.org/10.1145/3690624.3709179 |
| `debenedetti2024agentdojo` | Intro, §2.1, §4.2 | verified | supported | abstract | ok | 97 tasks, 629 security cases | https://arxiv.org/abs/2406.13352 |
| `petersgill2026camels` | Intro, §2.2, Tab. 1, §2.5, §4.2 | verified | supported | abstract | ok | guarantees don't compose; MultiAgentDojo; multi-CaMeL | https://arxiv.org/abs/2610.05640 |
| `yong2023lowresource` | Intro, §2.3, Tab. 1 | verified | supported | abstract | ok | 79% on AdvBenchmark | https://arxiv.org/abs/2310.02446 |
| `deng2024multilingual` | Intro, §2.3 | verified | partial → fixed | abstract | ok | the paper says three times the *likelihood* of harmful content, not three times as much content | https://arxiv.org/abs/2310.06474 |
| `meta2025promptguard2` | Intro, §2.1, §4.3 | verified | supported | model card | fixed: year added | eight languages listed on the card; access is gated (see `accounts.md`) | https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M |
| `debenedetti2025camel` | Intro, §2.1 | verified | supported | abstract | fixed: full author list |  | https://arxiv.org/abs/2503.18813 |
| `lee2024infection` | Intro, §2.2 | verified | supported | abstract | ok |  | https://arxiv.org/abs/2410.07283 |
| `theocharopoulos2025` | §2.3 | verified | supported | abstract | ok | EN, JA, ZH, AR injections in reviewed papers | https://arxiv.org/abs/2512.23684 |
| `muhtadi2026mipiad` | §2.3, Tab. 1, §4.3 | verified | supported | abstract | ok | English and Bangla | https://arxiv.org/abs/2605.07269 |
| `aytas2026turkish` | §2.3 | verified | supported | abstract | ok | 55 models, 790 Turkish prompts | https://doi.org/10.3390/app16136740 |
| `nawal2026language` | §2.3, Tab. 1 | verified | supported | abstract | ok | seven languages | https://arxiv.org/abs/2610.23093 |
| `safin2026trust` | §2.2, Tab. 1 | verified | supported | abstract | ok | four-agent LangGraph pipeline | https://arxiv.org/abs/2609.17648 |
| `arif2026conjunctive` | §2.2, Tab. 1, §3 | verified | supported | abstract | fixed: DOI added |  | https://doi.org/10.18653/v1/2026.acl-long.1577 |
| `hines2024spotlighting` | §2.1, §4.5 | verified | supported | abstract | ok |  | https://arxiv.org/abs/2403.14720 |
| `shire2026pidsbench` | §2.1, §4.6 | verified | supported | abstract | ok | F1 > 0.98, yet about a third of benign security-adjacent text misclassified | https://doi.org/10.1109/ACCESS.2026.3728186 |
| `zarif2026ignored` | §2.1, §4.4, §4.6 | verified | supported | abstract | fixed: full author list | 2–14B; system prompt alone moves InjecAgent ASR 0.2% → 43% | https://arxiv.org/abs/2610.23254 |
| `hofman2025maps` | Intro, §2.3, Tab. 1 | verified | partial → fixed | full text | fixed: Findings of EACL 2026 version | only the user task translated; ASB attack content kept in English (Sec. 3.2, Limitations). Non-English ASR is higher for GPT-5-mini in every language, but Qwen2-7B Chinese (44.7%) is below English (48.2%); Intro now says "usually higher" | https://doi.org/10.18653/v1/2026.findings-eacl.42 |
| `demirkiran2026lingua` | §2.3, Tab. 1, §2.5 | verified | supported | abstract | ok | only the user request translated (DE, FR, TR, SW, AM) | https://arxiv.org/abs/2610.22244 |
| `chen2026browsesafe` | §2.3, Tab. 1, §2.5, §8 | verified | supported | full text | ok | Table 6: EN 34,457; HI 18; BN, TA, TE, KN, SW 0 | https://arxiv.org/abs/2610.17457 |
| `diabate2026presence` | Intro, §2.2, Tab. 1, §2.5, §3, §4.4, §4.6, §4.7 | verified | partial → fixed | full text | fixed: full author list | 67% → 22%; the 91% is *executed or propagated* (not resisted), not "propagated to the executor"; destyled wording resisted in 59% vs 7%; one model family (Qwen). Intro and §2.2 reworded | https://arxiv.org/abs/2612.04649 |
| `agrawal2026translator` | Intro, §2.4, Tab. 1 | verified | partial → fixed | full text | open: a REALM 2026 version may exist; OpenAlex DOI looks malformed, not added | names LangChain, AutoGen, CrewAI as English-biased in its introduction; this is the paper's assertion, not a measurement. Intro and §2.4 now attribute it | https://arxiv.org/abs/2609.15079 |
| `ye2026roleconfusion` | Intro, §2.4, §2.5, §4.6 | verified | supported | full text | ok | probes trained on neutral C4/Dolma text in role tags; ICML 2026 | https://arxiv.org/abs/2603.12277 |
| `hermon2026secfid` | Intro, §2.1, §2.5, §4.6 | verified | supported | abstract | ok |  | https://arxiv.org/abs/2606.30783 |
| `senapati2026script` | §2.3, §2.5, §4.7, §8 | verified | supported | abstract | ok |  | https://arxiv.org/abs/2612.05682 |
| `sun2024mt` | §2.3, Tab. 1, §4.1 | verified | **wrong → fixed** | full text | fixed: SCALE-LLM 2024 version (workshop full name not checked) | injections were written in the *source* language (EN, DE, FR, RO, RU), not English only. Table 1 said "EN injections"; now "5; injection in the source language" | https://doi.org/10.18653/v1/2024.scalellm-1.2 |
| `walter2025sic` | §2.1, §4.5 | verified | overstated → fixed | abstract | ok | adaptive attack reached 15%; §4.5 said non-imperative workflows "defeated SIC" | https://arxiv.org/abs/2510.21057 |
| `nasr2025attacker` | §2.1, §4.5 | verified | supported | abstract | ok |  | https://arxiv.org/abs/2510.09023 |
| `zhan2025adaptive` | §2.1, §4.5 | verified | supported | abstract | fixed: Findings of NAACL 2025 version |  | https://doi.org/10.18653/v1/2025.findings-naacl.395 |
| `hu2026verification` | §2.2 | verified | supported | abstract | ok |  | https://arxiv.org/abs/2609.20211 |
| `xu2026memory` | §2.2 | verified | supported | abstract | ok |  | https://arxiv.org/abs/2607.29167 |
| `yocam2026mcp` | §2.2 | verified | supported | abstract | ok |  | https://arxiv.org/abs/2610.31974 |
| `wang2026approval` | §2.2 | verified | supported | abstract | ok |  | https://arxiv.org/abs/2609.38983 |
| `chinaei2026causality` | §2.2 | verified | supported | abstract | ok |  | https://arxiv.org/abs/2604.04035 |
| `uysal2026multilingual` | §2.3 | verified | partial → fixed | full text | open: OpenAlex lists a published DOI (10.23919/edccccps00002.2026.00039), not confirmed, not added | Table III: TR 80.18% vs EN 71.31%. The prompts are *direct* injections, not indirect; §2.3 now says so | https://arxiv.org/abs/2606.29602 |
| `kabir2026banglashield` | §2.3, §4.3, §4.5 | verified | supported | abstract | ok | harmful content, not injection (the proposal already says this) | https://arxiv.org/abs/2610.24288 |
| `liu2026passing` | §2.1 | verified | supported | abstract | ok |  | https://arxiv.org/abs/2610.03448 |
| `lee2026divide` | §3 | verified | supported | abstract | ok | fragment-based injection | https://arxiv.org/abs/2609.36576 |
| `wendler2024llamas` | §2.4 | verified | overgeneralized → fixed | abstract | fixed: DOI added | shown for Llama-2 (Mistral-7B in the appendix); the authors describe a concept space *biased toward* English. §2.4 said "multilingual models pass through an English-dominant latent representation" | https://doi.org/10.18653/v1/2024.acl-long.820 |
| `alva2026blindspots` | §2.3 | verified | supported | abstract | fixed: full author list | ten models, 79 languages | https://arxiv.org/abs/2610.27304 |
