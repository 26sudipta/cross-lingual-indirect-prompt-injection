# Phase 4 status — 14 December 2026

Implementation: pipeline, resumable runner, measurement scripts and Gemini client built. Local validation: **67 tests passed, no skips**, using Python 3.13, torch 2.15.0+cpu and transformers 5.27.0. Gate 4 remains open; local tests do not replace Kaggle evidence.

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

Before closing Gate 4: inspect full coverage and failure records, check detector outputs and judge labels, and obtain BanglaShield weights or explicitly decide to defer that comparator. Human judge accuracy and detector threshold calibration remain unvalidated; the pilot must address these before confirmatory runs.
