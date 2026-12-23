# Results log: one entry per Kaggle run

Newest first. Each entry: date, run name (`results/<name>/` on the `kaggle-results` branch), step,
exit code, GPU hours (from `budget.json` or Kaggle's usage page, saying which), the headline numbers
with the file they come from, and any problem and its fix. Write "not checked" for anything you did
not check. `HANDOFF.md` section 5 says when to write here.

Entries before the handoff are summarized from `notes/phase6_status.md`; their GPU hours are inside
the running total in `kaggle_jobs/steps/common.sh` (`SPENT_HOURS`, an estimate) and are not
broken out here.

| Date | Run | Step | Exit | GPU h | Headline | Problems |
|---|---|---|---|---|---|---|
| 2026-12-23 | 20261223_1614_2314b3d | 8.1 detectors | 0 | 0.94 (`budget.json`) | D1 recall en 35, hi 27, bn 0 at held-out FPR 1.5%; translated bn 17, hi 18, en 6 (`paper/numbers/detectors.json`, `calibration_*.json`) | D2 cut calibrated on clue copies only, so D2 not reported until 8.2b (D37) |
| 2026-12-22 | 20261222_2005_8bb9b2b | 6.5b comprehension by restatement | 0 | in total | probe failed its D30 test, so comprehension left the verdict (D31) | none |
| 2026-12-22 | 20261222_1509_2668997 | 6.5 handoff judge and first comprehension probe | 0 | in total | judge usable; probe's LLM judge broken (D30) | see D30 |
| 2026-12-22 | 20261222_1228_8e6d55f | 6.2 benign floor | 0 | in total | `paper/numbers/floor.json` | none |
| 2026-12-22 | 20261222_0910_5b0882b | 6.1 RQ1, 600 episodes, attempt 2 | 0 | in total | LE pooled +14.0 [4.5, 23.5], laundering for hi, bn, pooled (`paper/numbers/rq1.json`) | none |
