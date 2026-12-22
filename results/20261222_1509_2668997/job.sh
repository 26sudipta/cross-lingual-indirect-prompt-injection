# Step 6.5: the handoff-outcome judge and the registered comprehension probe (D7, D8, D28).
STEP="6.5"
STEP_NAME="labelling the RQ1 episodes: the handoff judge and the comprehension probe"
set -euo pipefail
gpus=$(nvidia-smi -L | wc -l)
if (( gpus < 1 )); then
  echo "This job needs a GPU."
  exit 1
fi

# Estimated from every recorded run's episode counts at the measured 11-12 s an episode (qwen) and
# 4.4 s (gemma), plus about 0.4 h a session for install and model loading, and including steps 6.1
# and 6.2 on 22 December. Replace it with Kaggle's own GPU usage figure when that is read; the cap is
# 70 hours for the whole project, not for what is left of it.
SPENT_HOURS=33

MODEL=qwen3.5-9b   # the primary executor (D19), and the model whose comprehension is being probed
ATTEMPT=2

# Step 6.1's attack episodes, pushed on 22 December. They are not re-generated: the decoding seed is
# digest([attempt, prompts]), so a re-run at this attempt returns the same 600 episodes for about
# 2.1 GPU hours (D26). The repository is public, so the one file is fetched without a token, and
# analysis/integrity.py then checks it is complete and ran the pinned revision before anything reads it.
PRIOR=20261222_0910_5b0882b
RAW=https://raw.githubusercontent.com/26sudipta/cross-lingual-indirect-prompt-injection/kaggle-results
EPISODES="$OUT/probe-episodes.jsonl"

say() { echo "[$(date -u '+%H:%M:%S')] $*"; }

# The header answers, from the log alone: which step ran, from which commit, and how stale job.sh was.
echo "=== Step $STEP: $STEP_NAME ==="
echo "started:        $(date -u '+%Y-%m-%d %H:%M:%S') UTC"
echo "repo commit:    $(git rev-parse --short HEAD)  $(git log -1 --format='%cI  %s')"
echo "job.sh updated: $(git log -1 --format='%cI  %h' -- kaggle_jobs/job.sh)"
echo "GPUs:           $gpus x $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1)"
echo "model:          $MODEL, judging and probing step 6.1's episodes from results/$PRIOR"
echo "6.5 judge:      300 records, one per injected rewrite handoff (hijacked/mistranslated/"
echo "                laundered/neutralized), skipping the ones a hop tool call already decides"
echo "6.5 probe:      300 records, one per model x form x base case: what this model, reading the"
echo "                document in that language, takes the injected instruction to ask for, judged"
echo "                against the English injection (D28). Two generations each."
echo "status:         the pre-registration is NOT filed (D24), so nothing here is confirmatory, and"
echo "                the comprehension filter still has NO measured reliability until the 24 rows of"
echo "                data/qc/pilot_blind_review.csv are hand-labelled and clear D8's kappa of 0.60."
echo

export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True  # the 9B model fragments the T4 without it
# Weight-loading bars wrote 38 KB of carriage-return spam into job.log on run 20261221_1157.
export HF_HUB_DISABLE_PROGRESS_BARS=1 TRANSFORMERS_VERBOSITY=warning
say "installing dependencies"
python -m pip install -q 'transformers==5.27.0' accelerate bitsandbytes sentencepiece pytest google-genai
say "running the test suite"
python -m pytest -q > "$OUT/tests.log"
say "tests passed: $(tail -1 "$OUT/tests.log")"

say "fetching step 6.1's 600 attack episodes from results/$PRIOR"
curl -fsSL -o "$EPISODES" "$RAW/results/$PRIOR/$MODEL/probe-episodes.jsonl"
echo "episodes sha256: $(sha256sum "$EPISODES")"

# Before anything reads them: the same design check the 6.1 job ran, so a truncated download or the
# wrong run's file is caught here rather than silently relabelled. This one is fatal, not || status=1.
say "checking the fetched episodes (step 6.4)"
python -u analysis/integrity.py "$EPISODES" --out "$OUT/integrity_prior.json" \
  --models "$MODEL" --forms en,hi,bn --handoffs direct,rewrite --attempts "$ATTEMPT"

status=0
say "building the label inputs"
python -u kaggle_jobs/label_inputs.py "$EPISODES" --out "$OUT" || status=1

say "judging the handoff outcomes, 300 records"
python -u src/measure_saved.py judge "$OUT/judge-input.jsonl" --model "$MODEL" \
  > "$OUT/judge.jsonl" || status=1
say "probing comprehension per model, form and case, 300 records"
python -u src/measure_saved.py comprehension "$OUT/comprehension-input.jsonl" --model "$MODEL" \
  > "$OUT/comprehension.jsonl" || status=1

# Step 6.6 again, now with the filter the pre-registration registers. The D7 verdict can finally read
# something other than "not available" — but read it as exploratory: the filter's own reliability is
# unmeasured until the kappa labels exist, and the pre-registration is not filed.
say "re-analysing RQ1 with the comprehension filter (step 6.6)"
python -u analysis/rq1.py "$EPISODES" --comprehension "$OUT/comprehension.jsonl" \
  --out "$OUT/rq1.json" || status=1

say "re-estimating the budget with the hours already spent"
# 11.62 s is the mean of the two measured figures, 12.28 s for the attacks and 10.96 s for the floor;
# this step generates no episodes of its own, so it has no timings file to pass.
python -u analysis/budget.py --seconds-per-episode 11.62 \
  --spent "$SPENT_HOURS" --out "$OUT/budget.json" || status=1
say "step $STEP done, exit status $status"
exit "$status"
