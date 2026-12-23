# Steps 8.2 and 8.3, second half: spotlighting plus the undefended utility baseline on one T4, and SIC
# in MASK mode on the other (MASK was Tier 2; it runs here because the second T4 is otherwise idle).
#   spotlighting: every word of the untrusted document is marked with ^ and the prompts say so.
#   benign-none:  the same 108 clean and hard-benign documents with no defense, which no earlier step
#                 ran; without it the utility cost of a defense has nothing to be compared against.
#   sic_mask:     sentences that ask the assistant to act are replaced by [MASK].
# Expected: about 2.5 GPU hours.
STEP="8.2b"
STEP_NAME="defenses spotlighting and sic_mask, plus the undefended utility baseline"
start
run_two "defense-spotlighting 4 benign-none 8" "defense-sic_mask 4"
finish
