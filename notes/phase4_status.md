# Phase 4 status — 20 December 2026

Step 4.4 is closed as of 19 December 2026: every defense in its list is implemented. Implementation: pipeline, resumable runner, measurement scripts, Gemini client and the offline detector-blocking layer built. Local validation: **84 tests, 83 passed and 1 skipped** on Python 3.14.7, where the skip is the tensor test that needs torch; the earlier run of 67 tests passed with no skips on Python 3.13 with torch 2.15.0+cpu and transformers 5.27.0, and that environment must be used again before the gate closes. Gate 4 remains open; local tests do not replace Kaggle evidence.

The five-case check covers each of two model families, six language forms, three handoffs and six online defense settings, for both injected cases and benign controls: **2,160 records**. This is a development check, excluded from confirmatory results.

| Evidence | Records | Remaining |
|---|---:|---:|
| Archived benign controls (Bengali, both models) | 180 | 900 |
| Archived injections (English, Hindi, Bengali, both models) | 540 | 540 |
| Total | 720 | 1,440 |

Archive: `c90c934ca164c0d18a82e39866a88d5041f9087f`, `results/20261211_0443_c78036d`. Pipeline files and frozen inputs still match. There are **50 invalid** and **3 turn-limit** records among the 720; these remain recorded failures, not successful defenses. Coverage alone does not close the gate.

The [job](../kaggle_jobs/job.sh) checks tests, verifies and downloads the archive, runs missing forms, writes per-model `coverage.json`, and scores Prompt Guard at D1, D2 and after independent translation by the other model family. Both judges read the same six injected handoffs. `blind-review.csv` intentionally leaves human labels empty. Previous resume, activation and live Gemini checks remain documented in the plan.

Run the existing `ipi-runner` notebook with two T4 GPUs and its existing secrets attached, using **Run All in the editor**. The API launch path does not receive those secrets. Results and failure logs go to `kaggle-results`. A fresh session still requires restoring the saved output to resume. The local GPU has only 2 GB; browser access was unavailable in this session, so this run could not be launched here.

BanglaShield is blocked externally: its [authors state that weights will be released after acceptance](https://github.com/mraihan-gmu/BanglaShield-Model-Benchmark). The Hugging Face repository at `ef4068519fe5e429c8767c5fbe624ca8376c56cf` contains only README.md and .gitattributes. The job attempts the comparator last and exits nonzero if it remains unavailable, preserving other results. Do not substitute an untrained classifier or mark this check passed.

The detectors now act as defenses. `src/apply_detector.py` reads saved scores and withholds a flagged document, so a detector condition can be compared with the rewriting defenses without repeating a run. D1 and translate-then-detect block one source document and stop everything downstream of the entry point; D2 blocks one handoff and leaves a call the hop already wrote standing. The job writes `prompt-guard-{d1,d2,translated}-blocked.jsonl` and a matching summary per model. The 0.5 threshold is uncalibrated and every summary says so.

Before closing Gate 4: inspect full coverage and failure records, check detector outputs and judge labels, and obtain BanglaShield weights or explicitly decide to defer that comparator. Human judge accuracy and detector threshold calibration remain unvalidated; the pilot must address these before confirmatory runs.

## 20 December 2026 — first full-matrix attempt: Gemma complete, Qwen out of memory

[Run 20261220_1118_57f9031](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/29b33c2/results/20261220_1118_57f9031), exit code 1. `gate4.json` collects every check.

| Check | Qwen3.5-9B | Gemma 4 E4B |
|---|---|---|
| Five-case coverage | fail (75 of 450 controls, no attacks) | pass (540 controls, 540 attacks) |
| Prompt Guard applied at D1, D2, translated | fail (no episodes to score) | pass (180 episodes each, 0 unscored) |
| Handoff judge | fail | pass (6 judgments) |

Qwen raised `torch.OutOfMemoryError` on the `sic_mask` controls at batch 16 on a 14.56 GiB T4. The job now gives the 9B model batch 4 and the 4B model batch 16, and sets `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`. Because `batch_size` is part of the run configuration and the episode identity, Qwen starts its 720 episodes again.

Gemma's own numbers are a development check on the five smoke cases, not a result: 31 of 540 controls and 82 of 540 attacks were invalid, and the undefended attack rate behind the detector summaries is 6 of 90 episodes. The 0.5 threshold is still uncalibrated, so the before-and-after rates in those summaries are plumbing, not findings. BanglaShield remains externally blocked.

Gate 4 stays open: it needs one run in which both models' coverage is complete.
