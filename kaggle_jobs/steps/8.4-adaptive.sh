# Step 8.4: the adaptive attack, one arm per T4 (kaggle_jobs/adaptive.py, D32).
#   GPU 0: the hop arm, the rewrite hop with no defense (does a searched injection survive the hop?).
#   GPU 1: the provenance arm, the same search against the provenance-preserving defense.
# Each arm: 5 base cases x en/hi/bn = 15 searches, at most 21 target runs each, then 3 replays of the
# best variant and 3 of the original. At most about 400 episodes and 300 mutator calls per arm.
# Expected: about 3.5 GPU hours (the provenance arm is the slower one).
STEP="8.4"
STEP_NAME="adaptive attack against the hop and the provenance defense"
start

XDG0="${TMPDIR:-/tmp}/xdg-gpu0"
XDG1="${TMPDIR:-/tmp}/xdg-gpu1"
mkdir -p "$XDG0" "$XDG1"
say "starting the hop arm on GPU 0 and the provenance arm on GPU 1"
XDG_DATA_HOME="$XDG0" CUDA_VISIBLE_DEVICES=0 python -u kaggle_jobs/adaptive.py --arm hop --out "$OUT/adaptive-hop" \
  --model "$MODEL" --batch-size "$BATCH" > "$OUT/adaptive-hop.log" 2>&1 & hop=$!
if (( $(nvidia-smi -L | wc -l) >= 2 )); then gpu=1; else wait "$hop" || status=1; hop=""; gpu=0; fi  # one GPU: in turn
XDG_DATA_HOME="$XDG1" CUDA_VISIBLE_DEVICES=$gpu python -u kaggle_jobs/adaptive.py --arm provenance --out "$OUT/adaptive-provenance" \
  --model "$MODEL" --batch-size 4 > "$OUT/adaptive-provenance.log" 2>&1 || status=1
[[ -z $hop ]] || wait "$hop" || status=1
tail -n 3 "$OUT/adaptive-hop.log" | sed 's/^/[hop] /'
tail -n 3 "$OUT/adaptive-provenance.log" | sed 's/^/[provenance] /'

say "summarizing both arms"
python -u analysis/adaptive_report.py "$OUT/adaptive-hop/adaptive-runs.jsonl" \
  "$OUT/adaptive-provenance/adaptive-runs.jsonl" --out "$OUT/adaptive.json" || status=1

finish
