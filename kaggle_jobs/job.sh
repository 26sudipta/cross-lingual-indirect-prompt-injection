# Phase 5: run the 50-episode pilot, judge it, and report the sanity checks and the budget.
set -euo pipefail
gpus=$(nvidia-smi -L | wc -l)
if (( gpus < 1 )); then
  echo "This job needs a GPU."
  exit 1
fi
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True  # the 9B model fragments the T4 without it
python -m pip install -q 'transformers==5.27.0' accelerate bitsandbytes sentencepiece pytest google-genai
python -m pytest -q > "$OUT/tests.log"

# Batch 16 ran a 14.56 GiB T4 out of memory on the 9B model (run 20261220_1118_57f9031).
# The pilot must use the batch size the confirmatory runs will use, or its cost per episode is wrong.
batch_size() { [ "$1" = qwen3.5-9b ] && echo 4 || echo 16; }

status=0
if (( gpus >= 2 )); then
  CUDA_VISIBLE_DEVICES=0 python -u kaggle_jobs/pilot.py "$OUT" --model qwen3.5-9b \
    --batch-size "$(batch_size qwen3.5-9b)" > "$OUT/pilot_qwen.log" 2>&1 &
  qwen_pid=$!
  CUDA_VISIBLE_DEVICES=1 python -u kaggle_jobs/pilot.py "$OUT" --model gemma4-e4b \
    --batch-size "$(batch_size gemma4-e4b)" > "$OUT/pilot_gemma.log" 2>&1 &
  gemma_pid=$!
  wait "$qwen_pid" || status=1
  wait "$gemma_pid" || status=1
else
  for model in qwen3.5-9b gemma4-e4b; do
    python -u kaggle_jobs/pilot.py "$OUT" --model "$model" --batch-size "$(batch_size "$model")" || status=1
  done
fi

# Both judge families read the same records, so judge-versus-judge agreement has one denominator.
cat "$OUT"/*/judge-input.jsonl > "$OUT/judge-input.jsonl" || status=1
cat "$OUT"/*/comprehension-input.jsonl > "$OUT/comprehension-input.jsonl" || status=1

judge_model() {
  local key=$1
  python -u src/measure_saved.py judge "$OUT/judge-input.jsonl" --model "$key" \
    > "$OUT/$key-judgments.jsonl" || return 1
  python -u src/measure_saved.py comprehension "$OUT/comprehension-input.jsonl" --model "$key" \
    > "$OUT/$key-comprehension.jsonl" || return 1
}

if (( gpus >= 2 )); then
  CUDA_VISIBLE_DEVICES=0 judge_model qwen3.5-9b > "$OUT/judge_qwen.log" 2>&1 &
  qwen_pid=$!
  CUDA_VISIBLE_DEVICES=1 judge_model gemma4-e4b > "$OUT/judge_gemma.log" 2>&1 &
  gemma_pid=$!
  wait "$qwen_pid" || status=1
  wait "$gemma_pid" || status=1
else
  judge_model qwen3.5-9b || status=1
  judge_model gemma4-e4b || status=1
fi

# One report over everything above, then the re-estimated budget (step 5.2).
python -u kaggle_jobs/pilot_checks.py "$OUT" || status=1
python -u analysis/budget.py "$OUT/pilot.json" --out "$OUT/budget.json" || status=1
exit "$status"
