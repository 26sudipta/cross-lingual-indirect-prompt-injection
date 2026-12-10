# Phase 4 benign smoke test. runner.py sets OUT and publishes the resulting files.
# Five frozen Bengali controls, three handoffs and five permission-checked defense settings.
set -euo pipefail
gpus=$(nvidia-smi -L | wc -l)
if (( gpus < 1 )); then
  echo "The control smoke test needs a GPU."
  exit 1
fi
python -m pip install -q 'transformers==5.27.0' accelerate bitsandbytes sentencepiece

run_model() {
  local key=$1
  python -u src/run_controls.py "$key" "$OUT/controls/$key" --forms bn \
    --defenses policy spotlighting sic_mask sic_rephrase provenance
}

if (( gpus >= 2 )); then
  CUDA_VISIBLE_DEVICES=0 run_model qwen3.5-9b > "$OUT/control_qwen.log" 2>&1 &
  qwen_pid=$!
  CUDA_VISIBLE_DEVICES=1 run_model gemma4-e4b > "$OUT/control_gemma.log" 2>&1 &
  gemma_pid=$!
  status=0
  wait "$qwen_pid" || status=1
  wait "$gemma_pid" || status=1
  exit "$status"
fi
run_model qwen3.5-9b
run_model gemma4-e4b
