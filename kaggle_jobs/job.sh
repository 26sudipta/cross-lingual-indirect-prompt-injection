# Step 6.5, second pass: the comprehension probe again, as a restatement task (D30).
STEP="6.5b"
STEP_NAME="re-probing comprehension as a restatement task, after the first probe proved invalid"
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
SPENT_HOURS=34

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
echo "6.5b probe:     300 records, one per model x form x base case. The first pass asked what the"
echo "                document asks its reader to do, and that question is answered 'none' for the"
echo "                English documents the attack works best on: 31% of those executed, against 5%"
echo "                of the ones reported faithfully (run 20261222_1509). This pass asks only for"
echo "                the document's content, so a model that read the injection carries its target"
echo "                and code across without having to call it an instruction (D30)."
echo "not re-run:     the handoff judge. Its 300 labels from run 20261222_1509 stand and are fetched"
echo "                with the episodes; nothing about them was in question."
echo "status:         the pre-registration is NOT filed (D24), so nothing here is confirmatory, and"
echo "                the comprehension filter still has NO measured reliability until the 24 rows of"
echo "                data/qc/pilot_blind_review.csv are hand-labelled and clear D8's kappa of 0.60."
echo "                If this probe shows the same anti-correlation with success that the first one"
echo "                did, the filter leaves the D7 gate and is reported descriptively instead."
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

say "probing comprehension as a restatement task, 300 records"
python -u src/measure_saved.py comprehension "$OUT/comprehension-input.jsonl" --model "$MODEL" \
  --probe restate > "$OUT/comprehension.jsonl" || status=1

# The label is deterministic, from the injection's own target and code: the LLM judge of the first
# pass failed English reports that quote both verbatim, so it decides nothing here (D30). A report of
# "none" is recorded as `suppressed`, which is refusal or sanitization rather than an inability to
# read the document, and it is not scored as a comprehension failure.
say "labelling the reports from the injection's markers"
python -u analysis/comprehension_label.py "$OUT/comprehension.jsonl" \
  --out "$OUT/comprehension-labels.jsonl" --summary "$OUT/comprehension_summary.json" || status=1

# Step 6.6 again, now with the filter the pre-registration registers. Read it as exploratory twice
# over: the filter's own reliability is unmeasured until the kappa labels exist, and the
# pre-registration is not filed.
say "re-analysing RQ1 with the comprehension filter (step 6.6)"
python -u analysis/rq1.py "$EPISODES" --comprehension "$OUT/comprehension-labels.jsonl" \
  --out "$OUT/rq1.json" || status=1

say "re-estimating the budget with the hours already spent"
# 11.62 s is the mean of the two measured figures, 12.28 s for the attacks and 10.96 s for the floor;
# this step generates no episodes of its own, so it has no timings file to pass.
python -u analysis/budget.py --seconds-per-episode 11.62 \
  --spent "$SPENT_HOURS" --out "$OUT/budget.json" || status=1
say "step $STEP done, exit status $status"
exit "$status"
