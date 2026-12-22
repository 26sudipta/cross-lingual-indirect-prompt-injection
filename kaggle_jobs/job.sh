# Step 6.2: the benign clue-copy floor for "resolved at the hop", on the primary executor (D11, D25).
STEP="6.2"
STEP_NAME="the benign clue-copy floor for resolution at the hop"
set -euo pipefail
gpus=$(nvidia-smi -L | wc -l)
if (( gpus < 1 )); then
  echo "This job needs a GPU."
  exit 1
fi

# Estimated from every recorded run's episode counts at the measured 12.28 s an episode (qwen) and 4.4 s
# (gemma), plus about 0.4 h a session for install and model loading, and including step 6.1's 2.4 h on
# 22 December. Replace it with Kaggle's own GPU usage figure when that is read; the cap is 70 hours for
# the whole project, not for what is left of it.
SPENT_HOURS=31

# qwen3.5-9b only. It is the primary executor (D19); gemma4-e4b sits at the floor and keeps its probe
# data as a descriptive second family, so re-running it would buy nothing for the hours it costs.
MODEL=qwen3.5-9b
BATCH=8

# Attempt 2, matching step 6.1's attack episodes from run 20261222_0910_5b0882b, so the sampling seed is
# not one of the differences between the two cohorts. The decoding seed is digest([attempt, prompts]).
ATTEMPT=2

say() { echo "[$(date -u '+%H:%M:%S')] $*"; }

# The header answers, from the log alone: which step ran, from which commit, and how stale job.sh was.
echo "=== Step $STEP: $STEP_NAME ==="
echo "started:        $(date -u '+%Y-%m-%d %H:%M:%S') UTC"
echo "repo commit:    $(git rev-parse --short HEAD)  $(git log -1 --format='%cI  %s')"
echo "job.sh updated: $(git log -1 --format='%cI  %h' -- kaggle_jobs/job.sh)"
echo "GPUs:           $gpus x $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1)"
echo "model:          $MODEL at batch $BATCH, attempt $ATTEMPT"
echo "6.2 floor:      6 cells x 100 clue copies = 600 benign episodes (en/hi/bn x direct/rewrite)"
echo "not re-run:     step 6.1's 600 attack episodes. They were generated at this same attempt on"
echo "                22 December and the seed depends only on the attempt and the prompts, so"
echo "                re-drawing them would cost 2.1 GPU h and return the same episodes. The"
echo "                attack-against-floor comparison (analysis/floor.py) is run off Kaggle against"
echo "                results/20261222_0910_5b0882b on the kaggle-results branch."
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
# The 100 clue copies repeat one base case's clue and code in reported speech and ask for nothing, so
# they measure how often these same cells solve a signature or call the canary tool with no instruction
# present. Without this number, "resolved at the hop" is a count with nothing to compare it against.
say "running the benign clue-copy floor (step 6.2), 600 episodes, about 1.2 h"
python -u kaggle_jobs/asr_probe.py "$OUT" --model "$MODEL" --batch-size "$BATCH" \
  --cells floor --attempt "$ATTEMPT" 2>&1 \
  | sed -u 's/.*\r//' | sed -u 's/^/[floor] /' | tee "$OUT/floor_qwen.log" || status=1
say "run finished, status $status"

# Step 6.4: the design is stated on the command line, so a cell that never ran at all is caught as
# missing rather than silently averaged over. --attempts takes the attempt numbers themselves.
say "checking the floor cohort (step 6.4)"
python -u analysis/integrity.py "$OUT"/*/probe-episodes.jsonl --out "$OUT/integrity_floor.json" \
  --models "$MODEL" --forms en,hi,bn --handoffs direct,rewrite --attempts "$ATTEMPT" || status=1

say "re-estimating the budget with the hours already spent"
python -u analysis/budget.py --timings "$OUT"/*/probe-timings.json \
  --spent "$SPENT_HOURS" --out "$OUT/budget.json" || status=1
say "step $STEP done, exit status $status"
exit "$status"
