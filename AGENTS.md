# Instructions for coding assistants

Read `HANDOFF.md` before any change. It says what is left (six Kaggle steps), how a run works, what
you may and may not fix, the decision rule for every step, and where results go.

The short version:
- Do not change the design, a threshold, a case list, the attempt number or a decision rule. Report
  surprising results; do not "fix" them.
- No AI attribution in commits or files. Stage files by name. Run `python -m pytest -q` before every
  push, and push to `main`.
- Report every result as it came out, nulls included. Never invent numbers.
