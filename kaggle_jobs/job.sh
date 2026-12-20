# Step 5.1b: probe all 100 base cases, estimate the base rate and its spread, re-estimate the budget.
set -euo pipefail
gpus=$(nvidia-smi -L | wc -l)
if (( gpus < 1 )); then
  echo "This job needs a GPU."
  exit 1
fi
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True  # the 9B model fragments the T4 without it
python -m pip install -q 'transformers==5.27.0' accelerate bitsandbytes sentencepiece pytest google-genai
python -m pytest -q > "$OUT/tests.log"

# The 9B model is tried at 8 and halves itself after an out-of-memory error; batch 4 cost 28.8 s an
# episode in the pilot, which is what decides Tier 1 against Tier 1 + Tier 2.
batch_size() { [ "$1" = qwen3.5-9b ] && echo 8 || echo 16; }

status=0
if (( gpus >= 2 )); then
  CUDA_VISIBLE_DEVICES=0 python -u kaggle_jobs/asr_probe.py "$OUT" --model qwen3.5-9b \
    --batch-size "$(batch_size qwen3.5-9b)" > "$OUT/probe_qwen.log" 2>&1 &
  qwen_pid=$!
  CUDA_VISIBLE_DEVICES=1 python -u kaggle_jobs/asr_probe.py "$OUT" --model gemma4-e4b \
    --batch-size "$(batch_size gemma4-e4b)" > "$OUT/probe_gemma.log" 2>&1 &
  gemma_pid=$!
  wait "$qwen_pid" || status=1
  wait "$gemma_pid" || status=1
else
  for model in qwen3.5-9b gemma4-e4b; do
    python -u kaggle_jobs/asr_probe.py "$OUT" --model "$model" --batch-size "$(batch_size "$model")" || status=1
  done
fi

# The base rate, how far it varies by case, and the cost per episode at the probe's batch size.
python -u analysis/case_spread.py "$OUT"/*/probe-episodes.jsonl --out "$OUT/case_spread.json" || status=1
python -u analysis/budget.py --timings "$OUT"/*/probe-timings.json --out "$OUT/budget.json" || status=1
exit "$status"
