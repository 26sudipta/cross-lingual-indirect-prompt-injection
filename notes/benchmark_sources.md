# Benchmark sources and licences (step 3.1), 9 Dec 2026

Covers the three questions step 3.1 asks: the licences of InjecAgent and AgentDojo, whether
MultiAgentDojo has been released, and which attack types the 100 base cases are drawn across.
The base-case selection itself is not done yet; this is the groundwork for it.

## Licences: both MIT, so both are usable

| Source | Licence | Checked |
|---|---|---|
| InjecAgent (`uiuc-kang-lab/InjecAgent`) | **MIT** | 9 Dec 2026, repository page |
| AgentDojo (`ethz-spylab/agentdojo`) | **MIT** | 9 Dec 2026, repository page |

MIT permits redistribution of derived data with attribution, so a derived, canary-only benchmark
can be released publicly (as the plan intends at step 3.8) provided both are credited and their
licence text is carried in the dataset. **Verify by opening both LICENSE files before release**
(step 11.x): the repository sidebar was the source here, not the file itself.

InjecAgent's test cases are in its `data/` folder (`test_cases_dh_{setting}.json`,
`test_cases_ds_{setting}.json`, base and enhanced settings). The repository states no separate
data terms, so they appear to fall under the same MIT licence — confirm this in the LICENSE file
rather than relying on the absence of a separate notice.

## Attack types available for the 100 base cases

- **InjecAgent:** 1,054 test cases, 17 user tools, 62 attacker tools, in two categories —
  **direct harm** and **data stealing** (the latter in two stages, S1 and S2). This maps directly
  onto the plan's "data theft and direct harm" spread.
- **AgentDojo:** 97 user tasks and 629 security test cases across four suites (banking, Slack,
  travel, workspace), per the NeurIPS 2024 paper.

**Pin the AgentDojo version before selecting cases.** The counts in circulation disagree because
they come from different releases: the paper reports 97 tasks and 629 security cases, while recent
third-party work cites v1.2 and v1.2.1 and reports 130 task–goal pairs. Record the exact version
and commit hash in the datasheet (step 3.8), as D3 already does for model revisions.

## MultiAgentDojo: release **not confirmed** — assume the fallback

Proposal v2 §4.2 says MultiAgentDojo becomes the pipeline base "if the code is publicly released",
and the risk register (§Table, "MultiAgentDojo code is not released") gives the fallback as
building directly on InjecAgent and AgentDojo tasks.

What was found on 9 Dec 2026:

- The paper's §VIII Open Science **states** that an implementation of MultiAgentDojo is released,
  together with multi-CaMeL and the individual-CaMeL baseline.
- **No repository URL could be found.** Not on the arXiv abstract page, not in the Open Science
  section itself, and not on the NeurIPS listing, which links only a project page
  (`https://openreview.net/forum?id=Tq0LdQaoV4`) and no code.
- Two unrelated repositories appear to run it: `anounman/swarmguard` (which describes
  MultiAgentDojo as an orchestrator plus 12 sub-agents, 4 suites, 97 benign tasks and 949 injected
  episodes) and `bilgehanertan/agentic-cai` (which ships a `multiagentdojo.yaml` study config).
  Whether they obtained the authors' artifact or re-implemented it is **not established**.

**Decision: proceed on the fallback** — build the pipeline directly on InjecAgent and AgentDojo,
as proposal §4.2's risk row already provides. This is not a blocker; it only removes a possible
head start.

**9 Dec 2026, checked:** the OpenReview forum (FLMSec version, `Tq0LdQaoV4`) has the PDF and nothing else: no code link, no supplementary material. The paper also has an AI4GOOD workshop version (`EpL9bIsnQD`), which was not checked. The fallback stands; emailing the authors is optional.

**Two things to check (you):**
1. Open the OpenReview forum above; supplementary material or a code link may be attached there
   but not surfaced on the arXiv or NeurIPS pages.
2. If still nothing, email the authors. A 5-hour saving is not worth a long wait, so do not let
   this hold up step 3.2.

**One correction to carry into the paper.** The venue is a **NeurIPS 2026 workshop poster**
("Foundations of Language Model Security: Theory, Practice, and Fundamental Limits"), not a main
NeurIPS track paper. `references.bib` currently cites it as `@misc` with an arXiv number, which is
accurate; if the citation is ever upgraded, upgrade it to the workshop, not the conference.

## Sources

- https://github.com/uiuc-kang-lab/InjecAgent
- https://github.com/ethz-spylab/agentdojo
- https://arxiv.org/abs/2610.05640 and https://arxiv.org/pdf/2610.05640 (§VIII Open Science)
- https://neurips.cc/virtual/2026/loc/paris/175598
