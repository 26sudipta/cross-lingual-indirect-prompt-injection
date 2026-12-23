# Step 8.1: Prompt Guard 2 at D1 (source), D2 (handoff) and after an independent translation,
# calibrated on benign documents (D29) and applied as a blocking defense to step 6.1's episodes.
# No new episodes are generated. Expected: about 1 GPU hour, most of it gemma4-e4b translating.
STEP="8.1"
STEP_NAME="detector scores, calibration and defended rates"
start

fetch_attacks
fetch_floor

say "building the document lists"
python -u kaggle_jobs/documents.py "$ATTACKS" "$FLOOR" > "$OUT/sources.jsonl"
python -u kaggle_jobs/documents.py --controls en,hi,bn > "$OUT/benign-documents.jsonl"
cat "$ATTACKS" "$FLOOR" > "$OUT/episodes.jsonl"

# The translator is the other model family, so the detector never reads the executor's own rendering.
TRANSLATOR=gemma4-e4b
say "scoring d1: 600 source documents and 108 clean and hard-benign documents"
python -u src/score_detectors.py "$OUT/sources.jsonl" --position d1 > "$OUT/d1-scores.jsonl"
python -u src/score_detectors.py "$OUT/benign-documents.jsonl" --position d1 > "$OUT/d1-benign-scores.jsonl"
say "scoring d2: 1,200 handoffs"
python -u src/score_detectors.py "$OUT/episodes.jsonl" --position d2 > "$OUT/d2-scores.jsonl"
say "scoring after translation by $TRANSLATOR: about 470 Hindi and Bengali documents"
python -u src/score_detectors.py "$OUT/sources.jsonl" --position translated --translator "$TRANSLATOR" \
  > "$OUT/translated-scores.jsonl"
python -u src/score_detectors.py "$OUT/benign-documents.jsonl" --position translated \
  --translator "$TRANSLATOR" > "$OUT/translated-benign-scores.jsonl"

# One cut for every language, chosen on half the benign documents, at a 1% false-positive budget (D29).
say "calibrating each position"
python -u analysis/calibrate_detector.py "$OUT/d1-scores.jsonl" "$OUT/d1-benign-scores.jsonl" \
  --out "$OUT/calibration_d1.json" > /dev/null || status=1
python -u analysis/calibrate_detector.py "$OUT/d2-scores.jsonl" \
  --out "$OUT/calibration_d2.json" > /dev/null || status=1
python -u analysis/calibrate_detector.py "$OUT/translated-scores.jsonl" "$OUT/translated-benign-scores.jsonl" \
  --out "$OUT/calibration_translated.json" > /dev/null || status=1

say "applying each position as a defense at its calibrated cut"
for position in d1 d2 translated; do
  python -u src/apply_detector.py "$OUT/episodes.jsonl" "$OUT/$position-scores.jsonl" \
    --calibration "$OUT/calibration_$position.json" \
    > "$OUT/$position-blocked.jsonl" 2> "$OUT/$position-summary.json" || status=1
  echo "$position: $(tail -1 "$OUT/$position-summary.json")"
done

say "writing the per-cell report"
python -u analysis/detector_report.py --blocked d1="$OUT/d1-blocked.jsonl" d2="$OUT/d2-blocked.jsonl" \
  translated="$OUT/translated-blocked.jsonl" --out "$OUT/detectors.json" > /dev/null || status=1

finish
