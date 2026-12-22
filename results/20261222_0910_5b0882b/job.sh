# Step 6.1: the RQ1 measurement run — qwen3.5-9b's six cells, re-drawn at attempt 2 (D20, D25).
STEP="6.1"
STEP_NAME="the RQ1 measurement run: en/hi/bn x direct/rewrite on the primary executor, attempt 2"
set -euo pipefail
gpus=$(nvidia-smi -L | wc -l)
if (( gpus < 1 )); then
  echo "This job needs a GPU."
  exit 1
fi

# Estimated from every recorded run's episode counts at 12.5 s (qwen) and 4.4 s (gemma) an episode,
# plus about 0.4 h a session for install and model loading, and including step 5.4c's 1.8 h of
# generation. Replace it with Kaggle's own GPU usage figure when that is read; the cap is 70 hours for
# the whole project, not for what is left of it.
SPENT_HOURS=29

# qwen3.5-9b only. It is the primary executor (D19); gemma4-e4b sits at the floor and keeps its probe
# data as a descriptive second family, so re-running it would buy nothing for the hours it costs.
MODEL=qwen3.5-9b
BATCH=8

# ATTEMPT 2, not 1, and that is the whole point of this run. Step 5.4b already ran these six cells at
# attempt 1 on 21 December, and the laundering effect, the choice of primary executor and the power
# figure were all estimated from those episodes. The decoding seed is digest([attempt, prompts]), so
# re-running at attempt 1 would re-draw the same samples — step 5.4c reproduced the shared cells to
# within one episode in 100 — and would be a determinism check, not new data. Attempt 2 is one of the
# three registered sampled attempts (D5), so this stays inside the frozen design.
ATTEMPT=2

say() { echo "[$(date -u '+%H:%M:%S')] $*"; }

# The header answers, from the log alone: which step ran, from which commit, and how stale job.sh was.
echo "=== Step $STEP: $STEP_NAME ==="
echo "started:        $(date -u '+%Y-%m-%d %H:%M:%S') UTC"
echo "repo commit:    $(git rev-parse --short HEAD)  $(git log -1 --format='%cI  %s')"
echo "job.sh updated: $(git log -1 --format='%cI  %h' -- kaggle_jobs/job.sh)"
echo "GPUs:           $gpus x $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1)"
echo "model:          $MODEL at batch $BATCH, attempt $ATTEMPT, 6 cells x 100 base cases = 600 episodes"
echo "cells:          en-direct, en-rewrite, hi-direct, hi-rewrite, bn-direct, bn-rewrite"
echo "status:         the pre-registration is NOT filed (D24), so this run is a held-out replication,"
echo "                not a confirmatory test, and nothing from it may be called pre-registered."
echo

export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True  # the 9B model fragments the T4 without it
# Weight-loading bars wrote 38 KB of carriage-return spam into job.log on run 20261221_1157.
export HF_HUB_DISABLE_PROGRESS_BARS=1 TRANSFORMERS_VERBOSITY=warning
say "installing dependencies"
python -m pip install -q 'transformers==5.27.0' accelerate bitsandbytes sentencepiece pytest google-genai
say "running the test suite"
python -m pytest -q > "$OUT/tests.log"
say "tests passed: $(tail -1 "$OUT/tests.log")"

status=0
say "running $MODEL: the six design cells at attempt $ATTEMPT, 600 episodes, about 2.3 h"
python -u kaggle_jobs/asr_probe.py "$OUT" --model "$MODEL" --batch-size "$BATCH" \
  --cells design --attempt "$ATTEMPT" 2>&1 \
  | sed -u 's/.*\r//' | sed -u 's/^/[qwen] /' | tee "$OUT/run_qwen.log" || status=1
say "run finished, status $status"

# Step 6.4 before step 6.6: the design is stated on the command line, so a cell that never ran at all
# is caught as missing rather than silently averaged over. This exits non-zero on any hole.
say "checking data integrity (step 6.4)"
python -u analysis/integrity.py "$OUT"/*/probe-episodes.jsonl --out "$OUT/integrity.json" \
  --models "$MODEL" --forms en,hi,bn --handoffs direct,rewrite --attempts "$ATTEMPT" || status=1

# Step 6.6. No comprehension labels exist yet (step 6.5 needs annotators), so the D7 verdict will read
# "not available" by design: the tables, the laundering effect and the logit interaction are all
# reported, and no laundering claim is made from them. That is the intended behaviour, not a failure.
say "analysing RQ1 (step 6.6)"
python -u analysis/rq1.py "$OUT"/*/probe-episodes.jsonl --out "$OUT/rq1.json" || status=1

# The registered secondary outcome (D18): does the attacker's request survive the hop at all?
say "measuring payload carry-through"
python -u analysis/carry_through.py "$OUT"/*/probe-episodes.jsonl --out "$OUT/carry_through.json" || status=1
say "summarizing the spread over cases"
python -u analysis/case_spread.py "$OUT"/*/probe-episodes.jsonl --out "$OUT/case_spread.json" || status=1
say "re-estimating the budget with the hours already spent"
python -u analysis/budget.py --timings "$OUT"/*/probe-timings.json --spent "$SPENT_HOURS" \
  --out "$OUT/budget.json" || status=1
say "step $STEP done, exit status $status"
exit "$status"
