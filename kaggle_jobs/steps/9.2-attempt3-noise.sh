# Step 9.2: the step 6.1 cells drawn again at attempt 3 (a new sampling seed, D25), direct on one T4
# and rewrite on the other, then the attempt-to-attempt noise check and RQ1 at attempt 3 and over both.
# Expected: about 1.5 GPU hours (300 episodes per T4).
STEP="9.2"
STEP_NAME="RQ1 cells again at attempt 3: draw-to-draw noise and the effect over two attempts"
start
fetch_attacks            # step 6.1, checked at attempt 2

ATTEMPT=3
run_two "design-direct 8" "design-rewrite 8"
THIRD=("$OUT/design-direct/$MODEL/probe-episodes.jsonl" "$OUT/design-rewrite/$MODEL/probe-episodes.jsonl")

say "noise check and RQ1 at attempt 3"
python -u analysis/attempt_noise.py "$ATTACKS" "${THIRD[@]}" --model "$MODEL" \
  --out "$OUT/attempt_noise.json" || status=1
python -u analysis/rq1.py "${THIRD[@]}" --out "$OUT/rq1_attempt3.json" > /dev/null || status=1
python -u analysis/rq1.py "$ATTACKS" "${THIRD[@]}" --out "$OUT/rq1_attempts23.json" \
  > /dev/null || status=1

finish
