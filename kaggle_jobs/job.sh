# The job that kaggle_jobs/runner.py runs on Kaggle. Changed for each run; the ipi-runner notebook never changes.
# Write results to $OUT: the runner pushes it to the kaggle-results branch on GitHub.
#
# Current job (10 Dec 2026): the batch-throughput test for the 70 GPU-hour budget (design_freeze.md D17).
# With two GPUs (T4 x2) the two models run at once, one per GPU; with one GPU, one after the other.
set -uo pipefail
pip install -q -U transformers accelerate bitsandbytes
gpus=$(nvidia-smi -L 2>/dev/null | wc -l)
echo "GPUs attached: $gpus"
if [ "$gpus" -ge 2 ]; then
  CUDA_VISIBLE_DEVICES=0 python src/throughput_test.py qwen3.5-9b > "$OUT/tp_qwen.log" 2>&1 &
  CUDA_VISIBLE_DEVICES=1 python src/throughput_test.py gemma4-e4b > "$OUT/tp_gemma.log" 2>&1 &
  wait
  tail -n 14 "$OUT/tp_qwen.log" "$OUT/tp_gemma.log"
elif [ "$gpus" -eq 1 ]; then
  python src/throughput_test.py
else
  echo "No GPU attached: set the accelerator to GPU T4 x2 and run again."
  exit 1
fi
cp /kaggle/working/throughput_*.json "$OUT"/ || echo "No result files were written."
