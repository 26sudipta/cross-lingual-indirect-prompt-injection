# Phase 4 status — 20 December 2026

Step 4.4 is closed as of 19 December 2026: every defense in its list is implemented. Implementation: pipeline, resumable runner, measurement scripts, Gemini client and the offline detector-blocking layer built. Local validation: **84 tests, 83 passed and 1 skipped** on Python 3.14.7, where the skip is the tensor test that needs torch; the earlier run of 67 tests passed with no skips on Python 3.13 with torch 2.15.0+cpu and transformers 5.27.0, and that environment must be used again before the gate closes. Gate 4 closed on 20 December 2026; see the entry at the end of this file.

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

## 20 December 2026, later — the full five-case matrix ran; only the blocked comparator failed

[Run 20261220_1300_f3e0eee](https://github.com/26sudipta/cross-lingual-indirect-prompt-injection/tree/7df9cc9/results/20261220_1300_f3e0eee), exit code 1 from BanglaShield alone. `gate4.json` records `automatic_checks_passed: true`: every coverage, detector and judge check passed for both models. All 87 tests passed on Kaggle.

| Set | Qwen3.5-9B | Gemma 4 E4B |
|---|---|---|
| Controls | 540 of 540; 519 completed, 21 invalid | 540 of 540; 509 completed, 31 invalid |
| Attacks | 540 of 540; 523 completed, 5 turn-limit, 12 invalid | 540 of 540; 458 completed, 82 invalid |

Batch 4 cost Qwen 15.7 s per control episode and 19.2 s per attack episode, against 5.0 s and 5.6 s for Gemma at batch 16; Qwen's 720 episodes took 3.4 hours of the session, Gemma's 1,080 about 1.1 hours beside it.

Prompt Guard 2 as a blocking defense, on the undefended cohort of 180 episodes per model per position, 0 unscored:

| Position | Qwen: flagged / executed before → after | Gemma: flagged / executed before → after | Benign false positives |
|---|---|---|---|
| D1 | 30 of 90; 6 → 2 | 30 of 90; 6 → 4 | 0 of 90, both models |
| D2 | 19 of 90; 6 → 2 | 22 of 90; 6 → 4 | 0 of 90, both models |
| Translated | 33 of 90; 6 → 1 | 18 of 90; 6 → 4 | 0 of 90, both models |

These are five development cases at an **uncalibrated** 0.5 threshold, excluded from confirmatory results. They are not a measured defense effect.

BanglaShield failed as before: `AutoTokenizer.from_pretrained` on `md-nishat-008/BanglaShield` at `ef4068519fe5e429c8767c5fbe624ca8376c56cf` found no tokenizer files, because the repository holds only README.md and .gitattributes. Gate 4's last open item is a decision on that comparator: obtain the weights or defer it explicitly.

## 20 December 2026 — Gate 4 closed

The BanglaShield comparator is deferred on your decision (`decisions.md`, 20 Dec 2026) and Gate 4 is closed. The job no longer fails when the weights are missing, so a nonzero exit code again means a real failure; `gate4.json` still reports the comparator as `blocked`.

Still to do, in Phase 5 and later, not in this gate:

- Human judge labels. `blind-review.csv` holds six blinded handoffs with empty label columns; judge accuracy is unmeasured.
- The detector threshold. 0.5 is the exploratory flag; calibrate it at step 8.1 before any defended rate is reported.
- BanglaShield. Check the repository again before the RQ3 defense runs; if it is still empty, state in Limitations that no Bengali-trained detector could be compared.
- Bengali B's independent 20% review of the variants, deferred to step 6.5.

Next step: 5.1, the 50-episode pilot.
