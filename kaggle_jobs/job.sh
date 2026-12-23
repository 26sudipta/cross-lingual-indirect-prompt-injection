# What the ipi-runner notebook runs. To run the next step, change only the STEP_FILE line below to
# the next file in HANDOFF.md's step queue, commit, push, then press Run All in the notebook.
STEP_FILE=${STEP_FILE:-kaggle_jobs/steps/7.2-7.3-probes-destyle.sh}

source kaggle_jobs/steps/common.sh
source "$STEP_FILE"
