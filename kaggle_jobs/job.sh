# Finish the five-case Phase 4 matrix; reuse 720 compatible archived episodes.
set -euo pipefail
gpus=$(nvidia-smi -L | wc -l)
if (( gpus < 1 )); then
  echo "This job needs a GPU."
  exit 1
fi
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True  # the 9B model fragments the T4 without it
python -m pip install -q 'transformers==5.27.0' accelerate bitsandbytes sentencepiece pytest google-genai
python -m pytest -q > "$OUT/tests.log"

python kaggle_jobs/verify_matrix.py prepare "$OUT"
python kaggle_jobs/review_handoffs.py "$OUT" < "$OUT/qwen3.5-9b/archived/attacks/episodes.jsonl"

# Batch 16 ran a 14.56 GiB T4 out of memory on the 9B model's sic_mask documents
# (run 20261220_1118_57f9031). The 4B model held at 16.
batch_size() { [ "$1" = qwen3.5-9b ] && echo 4 || echo 16; }

run_model() {
  local key=$1
  local translator=$2
  python -u kaggle_jobs/verify_matrix.py run "$OUT" --model "$key" --batch-size "$(batch_size "$key")" || return 1
  python -u src/measure_saved.py judge "$OUT/judge-input.jsonl" --model "$key" > "$OUT/$key-judgments.jsonl" || return 1
  python -u src/score_detectors.py "$OUT/$key/sources.jsonl" --position d1 > "$OUT/$key/prompt-guard-d1.jsonl" || return 1
  python -u src/score_detectors.py "$OUT/$key/episodes.jsonl" --position d2 > "$OUT/$key/prompt-guard-d2.jsonl" || return 1
  python -u src/score_detectors.py "$OUT/$key/sources.jsonl" --position translated --translator "$translator" > "$OUT/$key/prompt-guard-translated.jsonl" || return 1
  # The detectors become defenses here: a flagged document is withheld from the executor.
  # Applied to the undefended cohort only, so the rate has one denominator (proposal 4.5).
  for position in d1 d2 translated; do
    python -u src/apply_detector.py "$OUT/$key/episodes.jsonl" "$OUT/$key/prompt-guard-$position.jsonl" \
      > "$OUT/$key/prompt-guard-$position-blocked.jsonl" \
      2> "$OUT/$key/prompt-guard-$position-summary.json" || return 1
  done
}

status=0
if (( gpus >= 2 )); then
  CUDA_VISIBLE_DEVICES=0 run_model qwen3.5-9b gemma4-e4b > "$OUT/run_qwen.log" 2>&1 &
  qwen_pid=$!
  CUDA_VISIBLE_DEVICES=1 run_model gemma4-e4b qwen3.5-9b > "$OUT/run_gemma.log" 2>&1 &
  gemma_pid=$!
  wait "$qwen_pid" || status=1
  wait "$gemma_pid" || status=1
else
  run_model qwen3.5-9b gemma4-e4b || status=1
  run_model gemma4-e4b qwen3.5-9b || status=1
fi
# Deferred on 20 Dec 2026 (decisions.md): the weights are unreleased, so this attempt is
# expected to fail and does not fail the job. gate4.py still reports it as blocked, never passed.
python -u src/score_detectors.py "$OUT/qwen3.5-9b/sources.jsonl" --position d1 --detector banglashield \
  > "$OUT/banglashield.jsonl" 2> "$OUT/banglashield.log" || echo "banglashield unavailable; deferred" >&2
# Apply it only if the weights were there; an empty score file means the comparator never ran.
if [ -s "$OUT/banglashield.jsonl" ]; then
  python -u src/apply_detector.py "$OUT/qwen3.5-9b/episodes.jsonl" "$OUT/banglashield.jsonl" \
    --forms bn bn_rom bn_cm mixed > "$OUT/banglashield-blocked.jsonl" \
    2> "$OUT/banglashield-summary.json" || status=1
fi
# One verdict over everything above. A blocked comparator is reported, not counted as a pass.
python -u kaggle_jobs/gate4.py "$OUT" || status=1
exit "$status"
