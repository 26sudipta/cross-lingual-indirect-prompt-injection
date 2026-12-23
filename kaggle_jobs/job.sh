# What the ipi-runner notebook runs. Two modes:
# - One step: set STEP_FILE below to a file in HANDOFF.md's step queue, commit, push, press Run All.
# - A chain: STEP_FILE=chain runs every CHAIN entry in turn in one session ("Save Version" and leave
#   it), each pushed as its own run the moment it ends (kaggle_jobs/chain.sh).
STEP_FILE=${STEP_FILE:-chain}

# Step file and its estimated GPU hours, in HANDOFF.md's priority order. A step that does not fit in
# the time left in the session is skipped, not started.
CHAIN=(
  "kaggle_jobs/steps/8.2a-provenance-sic_rephrase.sh 3.0"
  "kaggle_jobs/steps/8.2b-spotlighting-sic_mask.sh 2.5"
  "kaggle_jobs/steps/8.4-adaptive.sh 3.5"
  "kaggle_jobs/steps/9.2-attempt3-noise.sh 1.5"
)

if [[ $STEP_FILE == chain ]]; then
  source kaggle_jobs/chain.sh
else
  source kaggle_jobs/steps/common.sh
  source "$STEP_FILE"
fi
