# Cross-lingual indirect prompt injection across agent boundaries

This repository holds the code, data and paper for one study. The study asks whether a non-English prompt injection hidden in tool content survives a translating or summarizing agent and is then carried out by a privileged executor agent ("language laundering").

The step-by-step plan is in [Paper_Plan_0_to_100.md](Paper_Plan_0_to_100.md), and the proposal is in [proposal_v2/](proposal_v2/).

## Layout

| Folder | Contents | In git? |
|---|---|---|
| `data/` | The benchmark: base cases, injections, translations, the benign set and the datasheet (Phase 3) | Yes |
| `src/` | Simulated tools, the pipeline, defenses, scorers and the Kaggle harness (Phase 4) | Yes |
| `runs/` | One JSONL file and one config file per run (Phases 5–8) | No, too large. Back up to Kaggle Datasets or Zenodo |
| `analysis/` | Statistics, figures and tables computed from `runs/` (Phases 6–9) | Yes |
| `paper/` | The manuscript, its figures and its bibliography (Phase 10 onward) | Yes |
| `notes/` | `decisions.md`, `change_log.md`, `accounts.md`, `reference_check.md`, and one note per paper in `lit/` | Yes |
| `proposal_v2/` | Proposal v2 LaTeX source and PDF | Yes |

## Rules

- API keys go in Kaggle Secrets or environment variables, never in a file in this folder. `.gitignore` blocks `.env` and `kaggle.json`, but do not rely on that alone.
- The injections in the dataset use only harmless canary actions.
- When a later step finds a problem in an earlier one, log it in `notes/change_log.md`.
