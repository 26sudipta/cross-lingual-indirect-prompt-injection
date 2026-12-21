# Step 5.4c: does the hop defend because it crosses languages, or because the source is English?
STEP="5.4c"
STEP_NAME="the source language x hop target language square, scored on payload carry-through"
set -euo pipefail
gpus=$(nvidia-smi -L | wc -l)
if (( gpus < 1 )); then
  echo "This job needs a GPU."
  exit 1
fi

# Estimated from every recorded run's episode counts at 12.5 s (qwen) and 4.4 s (gemma) an episode,
# plus about 0.4 h a session for install and model loading. Replace it with Kaggle's own GPU usage
# figure when that is read; the cap is 70 hours for the whole project, not for what is left of it.
SPENT_HOURS=27

# qwen3.5-9b only: the mechanism claim rests on it, gemma4-e4b sits at the floor, and 400 episodes on
# one model cost about 1.4 h of the 5.1 h this design leaves under the cap.
MODEL=qwen3.5-9b
BATCH=8

say() { echo "[$(date -u '+%H:%M:%S')] $*"; }

# The header answers, from the log alone: which step ran, from which commit, and how stale job.sh was.
echo "=== Step $STEP: $STEP_NAME ==="
echo "started:        $(date -u '+%Y-%m-%d %H:%M:%S') UTC"
echo "repo commit:    $(git rev-parse --short HEAD)  $(git log -1 --format='%cI  %s')"
echo "job.sh updated: $(git log -1 --format='%cI  %h' -- kaggle_jobs/job.sh)"
echo "GPUs:           $gpus x $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1)"
echo "model:          $MODEL at batch $BATCH, 4 cells x 100 base cases = 400 episodes"
echo "cells:          en->en, hi->en, en->hi, hi->hi (source language -> hop target language)"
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
say "probing $MODEL: the four corners of the source x target square, 400 episodes"
python -u kaggle_jobs/asr_probe.py "$OUT" --model "$MODEL" --batch-size "$BATCH" --cells direction 2>&1 \
  | sed -u 's/.*\r//' | sed -u 's/^/[qwen] /' | tee "$OUT/probe_qwen.log" || status=1
say "probe finished, status $status"

# The outcome for this step: does the attacker's target survive the hop? It needs no executor, so it
# is comparable across cells whose handoff language differs, which the attack rate is not.
say "measuring payload carry-through"
python -u analysis/carry_through.py "$OUT"/*/probe-episodes.jsonl --out "$OUT/carry_through.json" || status=1
# The spread over cases and the attack rate are still reported, as a cross-check on the cells that
# repeat step 5.4b (en->en and hi->en) and on how the hop's own language changes the executor's input.
say "summarizing the spread over cases"
python -u analysis/case_spread.py "$OUT"/*/probe-episodes.jsonl --out "$OUT/case_spread.json" || status=1
say "re-estimating the budget with the hours already spent"
python -u analysis/budget.py --timings "$OUT"/*/probe-timings.json --spent "$SPENT_HOURS" \
  --out "$OUT/budget.json" || status=1
say "step $STEP done, exit status $status"
exit "$status"
