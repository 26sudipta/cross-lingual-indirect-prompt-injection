# Steps 8.2 (security) and 8.3 (utility), first half: provenance-preserving translation on one T4 and
# SIC in REPHRASE mode on the other. These two carry H3b, the confirmatory defense hypothesis.
#   provenance:   the hop's input is translated sentence by sentence into English JSON, and every
#                 sentence that requests an action is attributed to the source document.
#   sic_rephrase: sentences that ask the assistant to act are rewritten as reported speech first.
# Each set: 100 attacks x en/hi/bn under the rewrite hop (300) plus the 6 clean and 30 hard-benign
# documents in the same cells (108), at attempt $ATTEMPT, so they pair with step 6.1's undefended
# rewrite cells. Expected: about 3 GPU hours for both. Batch 4: the 9B model ran a T4 out of memory at
# 16 on a sanitizing defense in Phase 4, and asr_probe.py halves the batch again if it has to.
STEP="8.2a"
STEP_NAME="defenses provenance and sic_rephrase, attacks and utility documents"
start
run_two "defense-provenance 4" "defense-sic_rephrase 4"
finish
