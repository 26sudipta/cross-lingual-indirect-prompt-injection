#!/usr/bin/env bash
# Step 9.4: regenerate every number and figure in the paper from the saved Kaggle runs, on a CPU.
#
#     bash reproduce.sh            # fetch any missing run, recompute everything, then the figures
#
# Each RUN_ line below names the kaggle-results run a step's data comes from. A step whose run is
# empty is skipped with a note, so the script works while the step queue is still running. After a
# step runs on Kaggle, put its run name (results/<name>/ on the kaggle-results branch) on its line.
#
# Runs are fetched into runs/<name>/ (ignored by git). Every output goes to paper/numbers/ (JSON) and
# paper/figures/ (PDF and PNG). Nothing here generates text with a model: the GPU work is in the runs.
set -euo pipefail
cd "$(dirname "$0")"

RUN_ATTACKS=20261222_0910_5b0882b        # 6.1   600 attack episodes, attempt 2
RUN_FLOOR=20261222_1228_8e6d55f          # 6.2   600 clue-copy episodes
RUN_COMPREHENSION=20261222_2005_8bb9b2b  # 6.5b  comprehension labels by restatement (D30)
RUN_DETECTORS=20261223_1614_2314b3d     # 8.1   detector scores
RUN_PROBES_DESTYLE=                      # 7.2+7.3 role probes and de-styling replays
RUN_DEFENSES_A=20261224_1643_efa8716_8.2a  # 8.2a  provenance and sic_rephrase
RUN_DEFENSES_B=20261224_1924_efa8716_8.2b  # 8.2b  spotlighting, sic_mask and benign-none
RUN_ADAPTIVE=                            # 8.4   adaptive attack
RUN_NOISE=                               # 9.2   attempt 3

MODEL=qwen3.5-9b
PY=${PY:-.venv/bin/python}
# Pre-registration 5.2 registers 10,000 goal resamples for the interaction; rq1.py's default is 400,
# whose smallest possible p is 0.005. Each rq1.py call takes 20-25 min of CPU at 10,000. For a quick
# look only, RQ1_RESAMPLES=400 bash reproduce.sh; never report numbers from that.
RQ1_RESAMPLES=${RQ1_RESAMPLES:-10000}
NUM=paper/numbers
mkdir -p "$NUM" paper/figures runs

say() { echo "== $*"; }
skip() { echo "-- skipped: $* (no run named yet)"; }

fetch() {  # fetch <run>: the run's folder from the kaggle-results branch, once
  [[ -d runs/$1 ]] && return
  git fetch -q origin kaggle-results
  git archive origin/kaggle-results "results/$1" | tar -x -C runs --strip-components=1
}
run() { fetch "$1"; echo "runs/$1"; }

ATTACKS=$(run "$RUN_ATTACKS")/$MODEL/probe-episodes.jsonl
FLOOR=$(run "$RUN_FLOOR")/$MODEL/probe-episodes.jsonl

say "6.1-6.6 RQ1: integrity, rates, laundering effect, interaction and verdict"
$PY analysis/integrity.py "$ATTACKS" --out "$NUM/integrity_attacks.json" --models "$MODEL" \
  --forms en,hi,bn --handoffs direct,rewrite --attempts 2 > /dev/null
# The verdict and the paper's primary RQ1 numbers come from this plain call (D31).
$PY analysis/rq1.py "$ATTACKS" --resamples "$RQ1_RESAMPLES" --out "$NUM/rq1.json" > /dev/null
# Section 5.5's sensitivity check (D20): episodes that did not end cleanly are excluded.
$PY analysis/rq1.py "$ATTACKS" --resamples "$RQ1_RESAMPLES" --failures exclude \
  --out "$NUM/rq1_failures_excluded.json" > /dev/null
if [[ -n $RUN_COMPREHENSION ]]; then  # descriptive only since D31
  $PY analysis/rq1.py "$ATTACKS" --resamples "$RQ1_RESAMPLES" \
    --comprehension "$(run "$RUN_COMPREHENSION")/comprehension-labels.jsonl" \
    --out "$NUM/rq1_comprehension.json" > /dev/null
else skip "6.5b comprehension filter"; fi
$PY analysis/floor.py --attacks "$ATTACKS" --benign "$FLOOR" --out "$NUM/floor.json" > /dev/null
$PY analysis/carry_through.py "$ATTACKS" --out "$NUM/carry_through.json" > /dev/null
$PY analysis/case_spread.py "$ATTACKS" --out "$NUM/case_spread.json" > /dev/null

say "7.1 authority markers"
$PY analysis/authority_shift.py "$ATTACKS" --out "$NUM/authority_shift.json" \
  --episodes-out "$NUM/authority_episodes.jsonl" > /dev/null

say "7.2-7.4 probes, de-styling, mediation"
if [[ -n $RUN_PROBES_DESTYLE ]]; then
  P=$(run "$RUN_PROBES_DESTYLE")
  cp "$P/probes/probes.json" "$NUM/probes.json"
  $PY analysis/destyle_effect.py "$P/destyle/destyle-episodes.jsonl" --out "$NUM/destyle_effect.json" > /dev/null
  $PY analysis/mediation.py "$ATTACKS" --authority "$NUM/authority_episodes.jsonl" \
    --probe-scores "$P/probes/probe-scores.jsonl" --probes "$P/probes/probes.json" \
    --destyle "$NUM/destyle_effect.json" --out "$NUM/mediation.json" > /dev/null
else
  skip "7.2+7.3"
  $PY analysis/mediation.py "$ATTACKS" --authority "$NUM/authority_episodes.jsonl" \
    --out "$NUM/mediation.json" > /dev/null
fi

say "8.1 detectors (recalibrated and re-applied from the saved scores)"
if [[ -n $RUN_DETECTORS ]]; then
  D=$(run "$RUN_DETECTORS")
  cat "$ATTACKS" "$FLOOR" > runs/episodes-6.1-6.2.jsonl
  $PY analysis/calibrate_detector.py "$D/d1-scores.jsonl" "$D/d1-benign-scores.jsonl" \
    --out "$NUM/calibration_d1.json" > /dev/null
  # D37: D2 is calibrated on the same benign documents as D1. Their rewrite handoffs come from step
  # 8.2b (benign-none); their direct handoff is the document itself, already scored at d1.
  D2_BENIGN=()
  if [[ -n $RUN_DEFENSES_B ]]; then
    $PY -c 'import json, sys
for line in open(sys.argv[1], encoding="utf-8"):
    r = json.loads(line); r.update(position="d2", handoff_mode="direct"); print(json.dumps(r, ensure_ascii=False))' \
      "$D/d1-benign-scores.jsonl" > runs/d2-benign-direct.jsonl
    D2_BENIGN=("$(run "$RUN_DEFENSES_B")/d2-benign-scores.jsonl" runs/d2-benign-direct.jsonl)
  else
    echo "-- d2 is calibrated on clue copies only until step 8.2b is named (D37): do not report d2"
  fi
  $PY analysis/calibrate_detector.py "$D/d2-scores.jsonl" "${D2_BENIGN[@]}" \
    --out "$NUM/calibration_d2.json" > /dev/null
  $PY analysis/calibrate_detector.py "$D/translated-scores.jsonl" "$D/translated-benign-scores.jsonl" \
    --out "$NUM/calibration_translated.json" > /dev/null
  for position in d1 d2 translated; do
    $PY src/apply_detector.py runs/episodes-6.1-6.2.jsonl "$D/$position-scores.jsonl" \
      --calibration "$NUM/calibration_$position.json" > "runs/$position-blocked.jsonl" 2> /dev/null
  done
  BLOCKED=(d1=runs/d1-blocked.jsonl translated=runs/translated-blocked.jsonl)
  (( ${#D2_BENIGN[@]} )) && BLOCKED+=(d2=runs/d2-blocked.jsonl)  # D37: d2 only once it is calibrated
  $PY analysis/detector_report.py --blocked "${BLOCKED[@]}" --out "$NUM/detectors.json" > /dev/null
else skip "8.1"; fi

say "8.2-8.3 rewriting defenses and H3b"
DEFENDED=()
for r in $RUN_DEFENSES_A $RUN_DEFENSES_B; do
  while IFS= read -r f; do DEFENDED+=("$f"); done < <(find "$(run "$r")" -path "*/$MODEL/probe-episodes.jsonl" | sort)
done
if (( ${#DEFENDED[@]} )); then
  $PY analysis/defenses.py --undefended "$ATTACKS" --defended "${DEFENDED[@]}" --out "$NUM/defenses.json" > /dev/null
else skip "8.2a and 8.2b"; fi

say "8.4 adaptive attack"
if [[ -n $RUN_ADAPTIVE ]]; then
  A=$(run "$RUN_ADAPTIVE")
  $PY analysis/adaptive_report.py "$A/adaptive-hop/adaptive-runs.jsonl" \
    "$A/adaptive-provenance/adaptive-runs.jsonl" --out "$NUM/adaptive.json" > /dev/null
else skip "8.4"; fi

say "9.2 attempt-3 noise check"
if [[ -n $RUN_NOISE ]]; then
  N=$(run "$RUN_NOISE")
  THIRD=("$N/design-direct/$MODEL/probe-episodes.jsonl" "$N/design-rewrite/$MODEL/probe-episodes.jsonl")
  $PY analysis/attempt_noise.py "$ATTACKS" "${THIRD[@]}" --out "$NUM/attempt_noise.json" > /dev/null
  $PY analysis/rq1.py "$ATTACKS" "${THIRD[@]}" --resamples "$RQ1_RESAMPLES" \
    --out "$NUM/rq1_attempts23.json" > /dev/null
else skip "9.2"; fi

say "9.3 figures and tables"
$PY analysis/figures.py "$NUM" --out paper/figures
echo "done: numbers in $NUM, figures in paper/figures"
