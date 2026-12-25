# The shared start of every step script. kaggle_jobs/job.sh sources this file, then one step file.
#
# A step file sets STEP and STEP_NAME, calls `start`, does its work, and ends with `finish`.
# Everything a step writes goes under $OUT, which kaggle_jobs/runner.py pushes to the kaggle-results
# branch as results/<time>_<commit>/, also when the step fails.
set -euo pipefail

# Hours of the 70 h GPU cap already used, all steps included. Update it after every Kaggle run,
# from Kaggle's own usage figure when you have it (HANDOFF.md, "GPU budget").
SPENT_HOURS=47

MODEL=qwen3.5-9b   # the primary executor (D19)
ATTEMPT=2          # the attempt step 6.1 drew (D25); defenses and re-runs pair with it
BATCH=8            # measured safe on the T4 for the 9B model; asr_probe.py halves it on out-of-memory

# Earlier runs that later steps read instead of re-generating them (D26). The repository is public,
# so a file is fetched without a token.
RAW=https://raw.githubusercontent.com/26sudipta/cross-lingual-indirect-prompt-injection/kaggle-results
RUN_ATTACKS=20261222_0910_5b0882b   # step 6.1: 600 qwen attack episodes, en/hi/bn x direct/rewrite
RUN_FLOOR=20261222_1228_8e6d55f     # step 6.2: 600 benign clue-copy episodes, same cells
RUN_JUDGE=20261222_1509_2668997     # step 6.5: the handoff judge's 300 labels

status=0   # a step sets status=1 on a failure it can survive, so the later reports still run

say() { echo "[$(date -u '+%H:%M:%S')] $*"; }

start() {
  local gpus
  STARTED=$(date +%s)
  gpus=$(nvidia-smi -L | wc -l)
  if (( gpus < 1 )); then
    echo "This job needs a GPU. In the notebook: Settings -> Accelerator -> GPU T4 x2."
    exit 1
  fi
  # The header answers, from the log alone: which step ran, from which commit, and how stale job.sh was.
  echo "=== Step $STEP: $STEP_NAME ==="
  echo "started:        $(date -u '+%Y-%m-%d %H:%M:%S') UTC"
  echo "repo commit:    $(git rev-parse --short HEAD)  $(git log -1 --format='%cI  %s')"
  echo "step file:      $STEP_FILE"
  echo "GPUs:           $gpus x $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1)"
  echo "GPU hours used: $SPENT_HOURS of 70 before this run"
  echo
  export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True  # the 9B model fragments the T4 without it
  export HF_HUB_DISABLE_PROGRESS_BARS=1 TRANSFORMERS_VERBOSITY=warning
  say "installing dependencies"
  python -m pip install -q 'transformers==5.27.0' accelerate bitsandbytes sentencepiece pytest google-genai
  say "running the test suite"
  python -m pytest -q > "$OUT/tests.log"
  say "tests passed: $(tail -1 "$OUT/tests.log")"
}

# fetch <run> <path inside the run> <destination>: one file from an earlier run on kaggle-results.
fetch() {
  curl -fsSL -o "$3" "$RAW/results/$1/$2"
  echo "fetched results/$1/$2 ($(wc -l < "$3") lines) sha256 $(sha256sum "$3" | cut -c1-16)"
}

# Step 6.1's attack episodes, checked before anything reads them. Fatal on a hole: a truncated
# download or the wrong run's file must stop the step here, not be silently analysed.
fetch_attacks() {
  ATTACKS="$OUT/attack-episodes.jsonl"
  fetch "$RUN_ATTACKS" "$MODEL/probe-episodes.jsonl" "$ATTACKS"
  python -u analysis/integrity.py "$ATTACKS" --out "$OUT/integrity_attacks.json" \
    --models "$MODEL" --forms en,hi,bn --handoffs direct,rewrite --attempts "$ATTEMPT"
}

# Step 6.2's benign clue-copy episodes, checked the same way.
fetch_floor() {
  FLOOR="$OUT/floor-episodes.jsonl"
  fetch "$RUN_FLOOR" "$MODEL/probe-episodes.jsonl" "$FLOOR"
  python -u analysis/integrity.py "$FLOOR" --out "$OUT/integrity_floor.json" \
    --models "$MODEL" --forms en,hi,bn --handoffs direct,rewrite --attempts "$ATTEMPT"
}

# run_set <set> <batch>: one asr_probe.py cell set at $ATTEMPT, into $OUT/<set>/, then its integrity
# check. Episodes land in $OUT/<set>/$MODEL/probe-episodes.jsonl, so two sets in one session never
# overwrite each other. Returns non-zero on any failure; the caller decides whether that is fatal.
run_set() {
  local rc=0
  say "running cell set $1 at batch $2, attempt $ATTEMPT, GPU ${CUDA_VISIBLE_DEVICES:-all}"
  python -u kaggle_jobs/asr_probe.py "$OUT/$1" --model "$MODEL" --batch-size "$2" --cells "$1" \
    --attempt "$ATTEMPT" > "$OUT/$1.log" 2>&1 || rc=1
  sed -i 's/.*\r//' "$OUT/$1.log"
  tail -n 12 "$OUT/$1.log" | sed "s/^/[$1] /"
  python -u analysis/integrity.py "$OUT/$1/$MODEL/probe-episodes.jsonl" --out "$OUT/integrity_$1.json" \
    --models "$MODEL" --forms en,hi,bn --attempts "$ATTEMPT" > /dev/null || rc=1
  say "cell set $1 finished, exit $rc"
  return "$rc"
}

# run_two "<set> <batch> [<set> <batch> ...]" "<set> <batch> ...": two queues of cell sets, one per
# T4, in parallel. Kaggle charges the session hour whichever GPUs are busy, so this halves the GPU
# hours of two sets run one after the other. With one GPU the queues run in turn.
run_queue() {
  local rc=0
  set -- $1
  while (( $# >= 2 )); do run_set "$1" "$2" || rc=1; shift 2; done
  return "$rc"
}
run_two() {
  if (( $(nvidia-smi -L | wc -l) >= 2 )); then
    CUDA_VISIBLE_DEVICES=0 run_queue "$1" & local first=$!
    CUDA_VISIBLE_DEVICES=1 run_queue "$2" & local second=$!
    wait "$first" || status=1
    wait "$second" || status=1
  else
    run_queue "$1" || status=1
    run_queue "$2" || status=1
  fi
}

# finish: how long the session ran (what the quota is charged), then the step's exit status.
finish() {
  local hours
  hours=$(python -c "print(round(($(date +%s) - $STARTED) / 3600 + 0.1, 2))")  # +0.1 h: clone and start-up
  echo "gpu hours this run: $hours (add it to SPENT_HOURS in kaggle_jobs/steps/common.sh)"
  printf '{"step": "%s", "hours_this_run": %s, "spent_before": %s}\n' "$STEP" "$hours" "$SPENT_HOURS" \
    > "$OUT/budget.json"
  say "step $STEP done, exit status $status"
  exit "$status"
}
