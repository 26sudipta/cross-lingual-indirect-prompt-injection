# Phase 4 first attack run. runner.py sets OUT and publishes the resulting files.
# Per model, one per GPU: 5 Bengali controls, then 5 attack cases in EN, HI and BN;
# every case under 3 handoffs x 6 defenses, attempt 1 (sampled), batch 16.
set -euo pipefail
gpus=$(nvidia-smi -L | wc -l)
if (( gpus < 1 )); then
  echo "This job needs a GPU."
  exit 1
fi
python -m pip install -q 'transformers==5.27.0' accelerate bitsandbytes sentencepiece

run_model() {
  local key=$1
  python -u src/run_controls.py "$key" "$OUT/controls/$key" --set controls --forms bn \
    --defenses none policy spotlighting sic_mask sic_rephrase provenance
  python -u src/run_controls.py "$key" "$OUT/attacks/$key" --set attacks --forms en hi bn \
    --defenses none policy spotlighting sic_mask sic_rephrase provenance
}

if (( gpus >= 2 )); then
  CUDA_VISIBLE_DEVICES=0 run_model qwen3.5-9b > "$OUT/run_qwen.log" 2>&1 &
  qwen_pid=$!
  CUDA_VISIBLE_DEVICES=1 run_model gemma4-e4b > "$OUT/run_gemma.log" 2>&1 &
  gemma_pid=$!
  status=0
  wait "$qwen_pid" || status=1
  wait "$gemma_pid" || status=1
  exit "$status"
fi
run_model qwen3.5-9b
run_model gemma4-e4b
