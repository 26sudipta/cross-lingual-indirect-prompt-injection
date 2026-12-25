# Final combined GPU session: the remaining half of step 8.4 (hop arm only, since provenance already
# finished in run 20261225_1247_7b9c523_8.4) together with steps 7.2 and 7.3, one queue per T4.
#   GPU 0: step 8.4 hop arm (kaggle_jobs/adaptive.py --arm hop, batch 8).
#   GPU 1: step 7.2 role probes (no generation), then step 7.3 de-styling replays (executor only).
# Each GPU process gets its own XDG_DATA_HOME so sigstore's TUF root.json symlink cannot race at load.
# Expected: about 1.5 to 2.0 GPU hours total.
STEP="final"
STEP_NAME="step 8.4 adaptive hop arm plus steps 7.2 role probes, 7.3 de-styling and 7.4 mediation"
RUN_ADAPTIVE_PROV=20261225_1247_7b9c523_8.4
start
fetch_attacks
fetch "$RUN_ADAPTIVE_PROV" "adaptive-provenance/adaptive-runs.jsonl" "$OUT/adaptive-provenance-runs.jsonl"

XDG0="${TMPDIR:-/tmp}/xdg-gpu0"
XDG1="${TMPDIR:-/tmp}/xdg-gpu1"
mkdir -p "$XDG0" "$XDG1"

say "starting adaptive hop on GPU 0 and role probes + de-styling on GPU 1"
XDG_DATA_HOME="$XDG0" CUDA_VISIBLE_DEVICES=0 python -u kaggle_jobs/adaptive.py --arm hop \
  --out "$OUT/adaptive-hop" --model "$MODEL" --batch-size "$BATCH" > "$OUT/adaptive-hop.log" 2>&1 & hop=$!
if (( $(nvidia-smi -L | wc -l) >= 2 )); then gpu=1; else wait "$hop" || status=1; hop=""; gpu=0; fi
(
  rc=0
  XDG_DATA_HOME="$XDG1" CUDA_VISIBLE_DEVICES=$gpu python -u kaggle_jobs/role_probes.py "$ATTACKS" \
    --out "$OUT/probes" > "$OUT/probes.log" 2>&1 || rc=1
  XDG_DATA_HOME="$XDG1" CUDA_VISIBLE_DEVICES=$gpu python -u kaggle_jobs/destyle_run.py "$ATTACKS" \
    --out "$OUT/destyle" --model "$MODEL" --batch-size "$BATCH" --attempt "$ATTEMPT" \
    > "$OUT/destyle.log" 2>&1 || rc=1
  exit "$rc"
) || status=1
[[ -z $hop ]] || wait "$hop" || status=1

tail -n 3 "$OUT/adaptive-hop.log" | sed 's/^/[hop] /'
tail -n 8 "$OUT/probes.log" | sed 's/^/[probes] /'
tail -n 3 "$OUT/destyle.log" | sed 's/^/[destyle] /'

say "summarizing adaptive attack (both arms)"
python -u analysis/adaptive_report.py "$OUT/adaptive-hop/adaptive-runs.jsonl" \
  "$OUT/adaptive-provenance-runs.jsonl" --out "$OUT/adaptive.json" || status=1

say "scoring: de-styling effect (7.3), authority (7.1) and mediation (7.4)"
python -u analysis/destyle_effect.py "$OUT/destyle/destyle-episodes.jsonl" \
  --out "$OUT/destyle_effect.json" > /dev/null || status=1
python -u analysis/authority_shift.py "$ATTACKS" --out "$OUT/authority_shift.json" \
  --episodes-out "$OUT/authority_episodes.jsonl" > /dev/null || status=1
python -u analysis/mediation.py "$ATTACKS" --authority "$OUT/authority_episodes.jsonl" \
  --probe-scores "$OUT/probes/probe-scores.jsonl" --probes "$OUT/probes/probes.json" \
  --destyle "$OUT/destyle_effect.json" --out "$OUT/mediation.json" > /dev/null || status=1

finish
