# Step 5.4b: probe all six cells, measure the laundering effect itself, re-estimate the budget.
STEP="5.4b"
STEP_NAME="probe all six cells over 100 base cases and measure the laundering effect"
set -euo pipefail
gpus=$(nvidia-smi -L | wc -l)
if (( gpus < 1 )); then
  echo "This job needs a GPU."
  exit 1
fi

# The 9B model is tried at 8 and halves itself after an out-of-memory error; batch 4 cost 28.8 s an
# episode in the pilot, which is what decides Tier 1 against Tier 1 + Tier 2.
batch_size() { [ "$1" = qwen3.5-9b ] && echo 8 || echo 16; }

# Timestamped phase line, so a stalled run shows where it stalled.
say() { echo "[$(date -u '+%H:%M:%S')] $*"; }

# The header answers, from the log alone: which step ran, from which commit, and how stale job.sh was.
echo "=== Step $STEP: $STEP_NAME ==="
echo "started:        $(date -u '+%Y-%m-%d %H:%M:%S') UTC"
echo "repo commit:    $(git rev-parse --short HEAD)  $(git log -1 --format='%cI  %s')"
echo "job.sh updated: $(git log -1 --format='%cI  %h' -- kaggle_jobs/job.sh)"
echo "GPUs:           $gpus x $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1)"
echo "batch sizes:    qwen3.5-9b=$(batch_size qwen3.5-9b)  gemma4-e4b=$(batch_size gemma4-e4b)"
echo

export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True  # the 9B model fragments the T4 without it
# Weight-loading bars wrote 38 KB of carriage-return spam into job.log on run 20261221_1157.
export HF_HUB_DISABLE_PROGRESS_BARS=1 TRANSFORMERS_VERBOSITY=warning
say "installing dependencies"
python -m pip install -q 'transformers==5.27.0' accelerate bitsandbytes sentencepiece pytest google-genai
say "running the test suite"
python -m pytest -q > "$OUT/tests.log"
say "tests passed: $(tail -1 "$OUT/tests.log")"

# Each model's own lines are prefixed and copied into this log, so progress is visible while it runs.
run_probe() {
  local model=$1 tag=$2
  python -u kaggle_jobs/asr_probe.py "$OUT" --model "$model" --batch-size "$(batch_size "$model")" 2>&1 \
    | sed -u 's/.*\r//' | sed -u "s/^/[$tag] /" | tee "$OUT/probe_$tag.log"
}

status=0
say "probing both models: en, hi and bn x direct and rewrite over all 100 base cases, 600 a model"
if (( gpus >= 2 )); then
  CUDA_VISIBLE_DEVICES=0 run_probe qwen3.5-9b qwen &
  qwen_pid=$!
  CUDA_VISIBLE_DEVICES=1 run_probe gemma4-e4b gemma &
  gemma_pid=$!
  wait "$qwen_pid" || status=1
  wait "$gemma_pid" || status=1
else
  run_probe qwen3.5-9b qwen || status=1
  run_probe gemma4-e4b gemma || status=1
fi
say "probes finished, status $status"

# The base rate, how far it varies by case, and the cost per episode at the probe's batch size.
say "summarizing the spread over cases"
python -u analysis/case_spread.py "$OUT"/*/probe-episodes.jsonl --out "$OUT/case_spread.json" || status=1
# With all four cells of each 2x2 present, LE is measured rather than simulated.
say "estimating the laundering effect"
python -u analysis/laundering_effect.py "$OUT"/*/probe-episodes.jsonl \
  --out "$OUT/laundering_effect.json" || status=1
say "re-estimating the budget"
python -u analysis/budget.py --timings "$OUT"/*/probe-timings.json --out "$OUT/budget.json" || status=1
say "step $STEP done, exit status $status"
exit "$status"
