# Runs the step files listed in CHAIN (kaggle_jobs/job.sh) one after another in one Kaggle session, for
# a "Save Version" run left unattended. Each step runs as its own bash process with its own output folder,
# exactly as a one-step run would, and is pushed to kaggle-results as its own run,
# results/<time>_<commit>_<step>/, the moment it ends. So a crash or the session limit loses at most the
# step in progress, and every RUN_ line of reproduce.sh takes one of those folder names as before.
# A step whose estimate does not fit in the time left is skipped, never started, so no GPU hour is spent
# on a step that cannot finish; a running step is stopped MARGIN_SECONDS before the limit and its partial
# output is pushed.
set -uo pipefail

LIMIT_SECONDS=${CHAIN_LIMIT_SECONDS:-41400}  # 11.5 h: Kaggle stops a session at 12 h; 30 min for clone, set-up, pushes
MARGIN_SECONDS=900                           # stop a running step 15 min before the limit, to push what it wrote
STEPS_ROOT="${OUT%/*}/steps"                 # outside $OUT, so the chain's own push does not repeat every step
commit=$(git rev-parse --short HEAD)
status=0
summary=()

echo "=== Chain of ${#CHAIN[@]} steps, limit $((LIMIT_SECONDS / 60)) min, commit $commit ==="
for entry in "${CHAIN[@]}"; do
  read -r file hours <<< "$entry"
  step=$(basename "$file" .sh)
  step=${step%%-*}
  left=$(( LIMIT_SECONDS - SECONDS ))
  need=$(awk "BEGIN { print int($hours * 3600) }")
  if (( need > left )); then
    echo "=== chain: SKIPPED $step: estimated $hours h, $((left / 60)) min left. Run it in the next session."
    summary+=("$step: skipped, did not fit")
    status=1
    continue
  fi
  dir="$STEPS_ROOT/$step"
  mkdir -p "$dir"
  cp kaggle_jobs/job.sh "$dir/job.sh"
  echo "=== chain: starting $step ($file), estimated $hours h, $((left / 60)) min left"
  OUT="$dir" STEP_FILE="$file" timeout "$(( left - MARGIN_SECONDS ))s" \
    bash -c 'source kaggle_jobs/steps/common.sh; source "$STEP_FILE"' 2>&1 | tee "$dir/job.log"
  rc=$?
  (( rc == 124 )) && echo "=== chain: $step was stopped at the time limit; pushing its partial output"
  echo "$rc" > "$dir/exit_code"
  name="$(date -u +%Y%m%d_%H%M)_${commit}_$step"
  if python kaggle_jobs/runner.py --push "$dir" "$name"; then
    summary+=("$step: exit $rc, results/$name")
  else
    summary+=("$step: exit $rc, PUSH FAILED (the files are in $dir and in this version's output)")
    rc=1
  fi
  (( rc == 0 )) || status=1
done

echo
echo "=== Chain summary ==="
printf '%s\n' "${summary[@]}"
exit "$status"
