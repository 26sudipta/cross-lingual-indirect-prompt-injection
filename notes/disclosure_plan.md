# Responsible disclosure plan (step 2.6, used at step 11.4), draft of 9 Dec 2026

## What triggers a disclosure

Any one of these, measured on the final data (Phase 9):

1. A detector's recall in a language or form is at least 20 points below its English recall at the same false-positive rate. Examples: Prompt Guard 2 at D1 on Bengali or romanized Bengali; BanglaShield on any form.
2. A published defense that this study evaluates loses most of its effect in a language it claims to cover.
3. A model executes canary injections laundered through its own translation at a rate at least 20 points above its English baseline (LE ≥ 20 points, two-condition rule met).

These thresholds are proposals. Change them before Phase 9, not after seeing the results.

## Whom to notify

| Finding | Notify | How |
|---|---|---|
| Prompt Guard 2 | Meta's Llama / Purple Llama maintainers | the security or vulnerability reporting channel named on the model card or in the PurpleLlama repository at the time (look it up at step 11.4; not checked now) |
| BanglaShield | its authors | the email address on the paper |
| Open-weight models (e.g. Qwen, Gemma) | the vendor | the vendor's published security or model-safety contact (look it up at step 11.4) |
| Gemini | Google | Google's vulnerability or AI-safety reporting channel (look it up at step 11.4) |

## What to send

- A short description of the failure.
- The canary-only examples that trigger it.
- The numbers with their confidence intervals.
- The planned publication date.

No weaponized payloads: the study has none (canary actions only).

## How long to wait

Notify at least **45 days** before submission or the RQ1 preprint, whichever comes first. If a maintainer asks for more time with a reason, extend once, up to 90 days in total. Record every message sent and received, with dates, in `notes/decisions.md`.

## Timeline check

- The RQ1 preprint (decision 9) is planned for about month 3. If it reports a trigger finding, disclosure must start about 6 weeks before it, i.e. right after the RQ1 analysis (step 6.6).
- Step 6.7 must check this before posting.
