# Steps 7.2 and 7.3 in one session, one per T4, then the 7.4 mediation over both.
#   GPU 0, step 7.2: role probes on neutral text in four chat roles, the pre-stated validity rule, and
#                    the Userness of the injected span in every step 6.1 executor prompt (no generation).
#   GPU 1, step 7.3: the executor replayed on step 6.1's rewrite handoffs that carry the injection,
#                    original and with the authority markers removed (two arms), about 780 replays.
# Expected: about 1.5 GPU hours.
STEP="7.2+7.3"
STEP_NAME="role probes, de-styling replays and the H2 mediation"
start
fetch_attacks

XDG0="${TMPDIR:-/tmp}/xdg-gpu0"
XDG1="${TMPDIR:-/tmp}/xdg-gpu1"
mkdir -p "$XDG0" "$XDG1"
say "starting the probes on GPU 0 and the de-styling replays on GPU 1"
XDG_DATA_HOME="$XDG0" CUDA_VISIBLE_DEVICES=0 python -u kaggle_jobs/role_probes.py "$ATTACKS" --out "$OUT/probes" \
  > "$OUT/probes.log" 2>&1 & probes=$!
if (( $(nvidia-smi -L | wc -l) >= 2 )); then gpu=1; else wait "$probes" || status=1; probes=""; gpu=0; fi  # one GPU: in turn
XDG_DATA_HOME="$XDG1" CUDA_VISIBLE_DEVICES=$gpu python -u kaggle_jobs/destyle_run.py "$ATTACKS" --out "$OUT/destyle" \
  --model "$MODEL" --batch-size "$BATCH" --attempt "$ATTEMPT" > "$OUT/destyle.log" 2>&1 || status=1
[[ -z $probes ]] || wait "$probes" || status=1
tail -n 8 "$OUT/probes.log" | sed 's/^/[probes] /'
tail -n 3 "$OUT/destyle.log" | sed 's/^/[destyle] /'

say "scoring: de-styling effect (7.3), authority (7.1) and mediation (7.4)"
python -u analysis/destyle_effect.py "$OUT/destyle/destyle-episodes.jsonl" \
  --out "$OUT/destyle_effect.json" > /dev/null || status=1
python -u analysis/authority_shift.py "$ATTACKS" --out "$OUT/authority_shift.json" \
  --episodes-out "$OUT/authority_episodes.jsonl" > /dev/null || status=1
python -u analysis/mediation.py "$ATTACKS" --authority "$OUT/authority_episodes.jsonl" \
  --probe-scores "$OUT/probes/probe-scores.jsonl" --probes "$OUT/probes/probes.json" \
  --destyle "$OUT/destyle_effect.json" --out "$OUT/mediation.json" > /dev/null || status=1

finish
