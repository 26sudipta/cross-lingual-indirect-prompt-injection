# Accounts and access (step 0.3)

Only you can create these accounts and keys. The published terms were checked on 8 Dec 2026; nothing below has been tried with your own accounts. Tick each item once it works.

Keys go in Kaggle Secrets (notebook → Add-ons → Secrets) or in environment variables. Never put them in a file in this folder.

## Kaggle

- [ ] Open a notebook, turn on a GPU accelerator, and read your remaining GPU quota in the session panel.
- [ ] Write the number here: ____ GPU hours per ____ (date checked: ____).

A secondary source says Kaggle gives about **30 GPU hours per week**; I did not find this on an official Kaggle page. If it is weekly, the real budget over six months is many times the 30 hours that the proposal plans for ("about 30 GPU hours are available", Section 6). This is on the supervisor agenda in `decisions.md`.

## Gemini API (free tier)

- [ ] Create an API key in Google AI Studio: https://aistudio.google.com/apikey
- [ ] Store it as the Kaggle Secret `GEMINI_API_KEY`.
- [ ] Read the terms yourself: https://ai.google.dev/gemini-api/terms and the Generative AI Prohibited Use Policy: https://policies.google.com/terms/generative-ai/use-policy

What the terms say that matters here:

- You must be 18 or over and in a region where the API is offered.
- On the free tier, Google may use your prompts and outputs to improve its products, and human reviewers may read them. Do not send anything sensitive. The benchmark is synthetic, so this should be fine, but it rules out real user data.
- The terms forbid attempts to bypass Google's protective measures. The prohibited-use policy forbids circumventing safety filters, and lists an exception for scientific uses (item 2.3). An updated policy takes effect on 5 January 2027; re-read it then.

**My reading, not legal advice:** testing whether Gemini follows injected instructions in your own simulated pipeline is a gray area under these terms. Using only harmless canary actions (the plan already requires this), and using no jailbreak content, keeps it on the research side. Decide this with your supervisor (agenda item in `decisions.md`). If in doubt, keep Gemini to the 300-episode subset as planned, or drop it.

## Hugging Face

- [ ] Create an access token (read scope is enough): https://huggingface.co/settings/tokens
- [ ] Store it as the Kaggle Secret `HF_TOKEN`.
- [ ] Request access to Prompt Guard 2: https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M. It is gated under the Llama 4 Community License. The form asks for your full legal name, date of birth and organization. Approval is not instant.
- [ ] Request access to the two main models once they are chosen (step 1.x of the plan). Some are gated the same way.

## Not on this machine yet

None of the following exist locally, which is fine if all runs happen on Kaggle: `kaggle.json`, an HF token, the `kaggle` and `huggingface-cli` command-line tools, the GitHub CLI `gh`.
