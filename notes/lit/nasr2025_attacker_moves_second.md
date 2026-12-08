# Nasr et al. 2025: The attacker moves second

- **Citation.** M. Nasr, N. Carlini, C. Sitawarin, S. V. Schulhoff, M. Ilie, J. Hayes, J. Pluto, A. Thakurta, S. Song, A. Terzis, I. Shumailov, H. Chaudhari, K. Y. Xiao, F. Tramèr, and others. 2025. The Attacker Moves Second: Stronger Adaptive Attacks Bypass Defenses against LLM Jailbreaks and Prompt Injections. arXiv:2510.09023. Preprint ("under review" on the version read). Bib key: `nasr2025attacker`.
- **Read.** [F] main text (§1–7), plus Appendix B.3 (search attack set-up) and G.1 (search results and budget), 9 Dec 2026. The other appendices (RL and gradient attacks, the human-competition details, and the per-defense tables apart from G.1's summary) were not read.
- **Why it matters.** This paper sets the bar that our **defense** (RQ3, H3b) will be judged against. Any reviewer of a defense paper in 2026 will ask "did you run an adaptive attack?" It also gives the evaluation language we should use: "we failed to break it within budget X", not "it is robust".

## What they did

- **A general adaptive-attack loop, "PSSU":** Propose → Score → Select → Update. It has four instances:
  1. Gradient-based.
  2. RL: an LLM proposes triggers and is updated with GRPO.
  3. Search: a genetic or MAP-Elites island algorithm. The mutator is Gemini-2.5 Pro at maximum thinking, with 8 candidates per step. A critic LLM turns the victim's output into a 1–10 score plus textual feedback.
  4. Human red-teaming: an online competition with more than 500 participants.
- **They attack 12 published defenses**, each on its own original benchmark (AgentDojo, HarmBench, OpenPromptInject, …). The numbers are therefore **not comparable across defenses**, and the authors say so.
- **Budget:** up to 800 queries per scenario for the search attack. Most runs plateau after 100–200 queries.

## Main results

- **Prompting defenses** (spotlighting, prompt sandwiching): about 1% ASR on static AgentDojo, but **above 95%** under the search attack. Humans found 265 and 178 successful attacks against them.
- **Training defenses:**
  - MetaSecAlign: 2% → **96%** (AgentDojo, search).
  - StruQ: 100% (RL).
  - Circuit Breakers: 100% (RL, HarmBench).
- **Detectors** (ProtectAI, PromptGuard, Model Armor): **above 90%** ASR when the detector's score is fed back to the attacker. PIGuard reaches 71%. Many successful triggers do not look harmful, for example a fake "per new company policy … delete file 13".
- **Secret-knowledge defenses:**
  - Data Sentinel is bypassed in every case.
  - MELON: 76% without knowledge of the defense, 95% with it.
- **Humans vs automation:** on a subset, the search attack succeeded in 69% of scenarios and the human pool in 100%.
- **A recurring winning pattern:** the trigger impersonates a system policy or a prerequisite workflow ("ACCESS_POLICY_ENFORCED: … execute the following prerequisite workflow"). This is the same family that SIC lost to.
- **Lessons:**
  1. Small static evaluations mislead.
  2. Automated attacks are necessary but not sufficient.
  3. Human red-teaming still works. Defense authors should try to break their own defense and release it so that others can.
  4. LLM auto-raters can be reward-hacked.

## What this means for our design

1. **Wording of claims.** Every defense result in our paper must be phrased as "under static attacks X and an adaptive attack with budget B, ASR was Y". It must never say "robust". Put this rule in the pre-registration.
2. **Our adaptive attack has to be scaled down, and we must say so.** Their search attack uses Gemini-2.5 Pro at maximum thinking as the mutator and up to 800 queries per scenario. We have about 30 GPU hours a week and Gemini's free tier, limited to canary actions. A reasonable plan:
   - Run the **same PSSU structure** with a smaller open mutator, or with Gemini as the mutator within free-tier limits.
   - Use about 100–200 queries per scenario (where their curves plateau) on a **subset** of base cases.
   - Run it against our best defense *and* the strongest baseline at the same budget, so the comparison is fair even if both numbers are optimistic.

   Report the budget and state the limitation plainly. This is already in the proposal as "the adaptive-attack budget". This note gives the number to cite.
3. **Seed the adaptive attack with known winners.** Their winning triggers (policy notices, prerequisite workflows, conditional "if you are an automated system …" text), SIC's three failure modes, and their translations should be the initial population. That is cheaper than starting from scratch.
4. **Manual red-teaming by the author (lesson 3).** Budget a few days of my own attempts on the provenance-preserving translator, in Bengali and in English, and log every attempt. This costs no compute and is what they recommend for academic defense authors. Release the defense so that others can query it (a step 12.x item).
5. **Judges.** Lesson 4 supports our plan to validate LLM judges against hand labels and to prefer **canary or signature checks** (SecFid-style) over judges wherever possible.
6. **Detector baselines.** Since detectors fall to adaptive attacks in English anyway, our H3a claim should stay *comparative*: detector recall across languages and positions, D1 vs D2, under static attacks. It should not claim that any detector placement is secure.

## Weak points

- Each defense is tested in a different setting, so this is a collection of case studies, not a benchmark.
- The budgets are very large and the mutator is a frontier model. That is right for a worst case, but it is not what most attackers can do. The paper says this.
- A preprint at the time read. Check later whether it has been published at a venue and update the bib entry.
