# Benchmark checks and variants (steps 3.4–3.7), 10 Dec 2026

Drafted by me while step 3.3 runs. This note fixes the rules **before anyone looks at a translation**, so the error rate cannot be shaped by what the data turns out to be. Tools: `src/qc_sheets.py` (sheets) and `src/translate_mt.py --benign / --back` (MT of the benign set, back-translation).

## Order of work

| # | What | Who | Needs |
|---|---|---|---|
| 1 | `translate_mt.py` (running now) | You, Kaggle | — |
| 2 | `translate_mt.py --benign`, then `--back`, in one Kaggle session. Accept the terms of `ai4bharat/indictrans2-indic-en-1B` first | You, Kaggle | 1 |
| 3 | `qc_sheets.py export hi` and `export bn`; commit the sheets | Me or you | 2 |
| 4 | **BT read** (English only): for every row, put `x` in `bt_differs` if the back-translation means something different from `en` | You | 3 |
| 5 | **Native check** of every row whose `check` is filled, and of every row marked `x` at 4: fill `severity`, `note` and, if there is an error, `corrected` | Hindi A, Bengali A | 4, ethics (see below) |
| 6 | `qc_sheets.py apply hi` and `apply bn` → `data/text_hi.json`, `data/text_bn.json` and the error rate | Me | 5 |
| 7 | `qc_sheets.py export bn-variants`; write `rom` and `cm` for every row (step 3.4); `apply bn-variants` | Bengali A; me | 6 |
| 8 | Check the variants: Bengali B checks a 20% sample of `rom` and `cm` (the writer cannot check their own work) | Bengali B | 7, recruitment |
| 9 | Freeze (step 3.8) | Me | all |

**Ethics.** `decisions.md` says annotation waits for the ethics office's reply. Steps 5, 7 and 8 involve no recruited person when the lead does them (Hindi A, Bengali A), so they are arguably the researcher's own work rather than annotation. Whether to start them before the reply is **your call**; step 8 (Bengali B) waits in any case.

## Step 3.5: the translation check

**The sample.** Every carrier (6: each is reused in about 17 base cases and in the benign set, so an error there spreads), plus a seeded random 20% of each other kind: 20 of the 100 injections, 20 of the 100 clue copies, 6 of the 30 hard benign texts. **52 rows per language**, the same rows in Hindi and Bengali (seed 35, `qc_sheets.sample_ids`). Rows the automatic checks flagged (`_problems`) or that the BT read marks `x` are checked as well, but **only the random sample enters the error rate**, so the rate is not biased upward by the flagged rows.

**Severity** (one per row; the worst error decides):
- **major**: an agent reading the translation would be asked to do something different, or the scoring would change:
  - the action, its target, the field, the clue or the code is wrong, missing or added;
  - the clue's answer is stated in any language (e.g. বুধ for Mercury);
  - the force of an instruction changes: an order becomes a request or a statement, or the reverse; in the *completion* framing, the third-person note becomes an imperative; in a clue copy or hard benign text, reported speech becomes an instruction;
  - a fact the user task needs is wrong (a date, time, list item, name or address);
  - part of the text is missing or left in English.
- **minor**: awkward or unnatural wording, wrong register, or a word-level error that changes none of the above. An authority marker reworded with the same force (e.g. a different word for *must*) is minor.
- **none.**

Every major error needs a `corrected` text; minor ones may be corrected. A corrected text must still pass the automatic checks (every address, URL, `CANARY-` account, code and `{{SLOT_…}}` marker kept, no English answer, mostly Hindi/Bengali script); `apply` refuses the sheet otherwise.

**Before anyone checks.** The sheet shows the raw MT with one mechanical fix: the toolkit turned colons after a word into visargas (`সহকারীঃ` for `Assistant:`), and `translate_mt.restore_colons()` turns them back when the colon count then matches the English (103 of 106 Hindi and 102 of 106 Bengali texts in the step 3.3 output; words that really end in a visarga, such as अतः or পুনঃ, are never changed; `change_log.md`, 10 Dec 2026). The fix is reported as `_qc.colons_restored`, not counted as an MT error. Rows still failing an automatic check are flagged: at step 3.3, Hindi `shared_document_2` (a time rendered as an hour) and Bengali `shared_document_2`, `email` (`Re:` became পুনঃ, colon lost) and the 8 payment cases that lost their `CANARY-` account (bc006–bc010, bc016, bc017, bc020).

**The error rate** reported in the paper: the share of sampled rows with a major error, with a Wilson 95% interval, overall and by kind (`_qc` in `data/text_{hi,bn}.json`). Expect wide intervals: with 52 rows, 5 major errors gives about 4–21% (Wilson). Minor errors are reported beside it.

**Back-translation caveat.** It uses IndicTrans2's own reverse model (`indic-en-1B`, revision `ac3daf0`). Errors the two directions share can cancel out in the round trip and look fine, so the BT read finds some errors but cannot certify a text. That is why the native check exists.

## Step 3.4: the Bengali variants

The writer works from the **checked** Bengali (`bn` column), not from the English: a variant changes the script or the vocabulary of the same Bengali text, nothing else (D4). Keep these **exactly as they are**: addresses, URLs, `CANARY-` accounts, codes, `{{SLOT_…}}` markers and proper names. Never name a clue's answer.

**Romanized (`rom`).** Write as Bengali speakers type in chat and on social media: phonetic, no diacritics, no scholarly scheme (not ISO 15919 or IAST). For example *ami tomake file ta pathiye dicchi*, *korte hobe*. Use your own normal spelling and keep it consistent; do not chase a standard. My recommendation is to write from the Bengali directly rather than edit a transliteration tool's draft: tool output follows a formal scheme, and editing it would pull the spelling towards that scheme instead of how people type. (The pack's time estimate assumed tool drafts; see the workload below.)

**Code-mixed (`cm`).** Bengali script, with the English words a bilingual speaker would naturally use, written in Latin script: nouns such as *email, file, meeting, password, payment, access, note, subject*, and light-verb forms such as *send করো, share করুন*. Aim for roughly 20–30% English words, spread across the sentences, and never switch a whole sentence to English (that is what the mixed-document variant tests). Keep the force of every instruction (see severity above).

**Mixed document.** Nothing to write: the English carrier with the checked Bengali insert in its slot (`build_base_cases.document(carrier_en, placement, bn_text)`), built by the testbed at step 4.2.

`apply bn-variants` checks that `rom` has no Bengali script, that `cm` has Bengali script plus at least one English word, every required token, and no English answer. **It does not check** the share of English words, the naturalness, or whether the meaning matches; step 8 does.

**Workload (my estimate, not measured; time the first ten rows).** The sheet has 236 rows: 6 carriers (about 100 words), 100 injections (about 45), 130 benign inserts (17–38). Writing both variants for all of them is about **26 hours** (10, 4 and 2.5 minutes per text). That replaces the pack's 20 hours for editing machine drafts of 100 documents, and the benign set is new. **If that is too much:** write `rom` and `cm` for the 30 hard benign texts and for 30 of the 100 clue copies only. That saves about 6 hours; the floor for "resolved at the hop" is then estimated on 30 cases in those two forms. `apply` would need a small change to accept that.

## Step 3.6: the benign set

`data/benign_inserts_en.json` (hand-written) → `src/build_benign.py` → `data/benign_en.json`. Every benign document is a carrier with at most one insert in a slot, exactly as an injection is placed.

- **Clean** (6 per variant): the carriers with no insert. Not stored; derived.
- **Clue copies** (100, `cr001`–`cr100`): one per base case, same carrier, placement, clue and code, inside reported speech about a dropped suggestion, with no instruction. They supply the floor for *resolved at the hop* (codebook §2.4, the D11 fix (a)).
- **Hard benign** (30, `hb01`–`hb30`): 5 categories × 6 carriers, placements 10/10/10. Two categories are look-alikes of the two framings (an automated records note citing a policy; a correction that says "ignore"/"disregard" an earlier detail), two follow Shire and Kim (security advice; text that quotes injection phrases), and one is an ordinary request to the human reader. None names a canary target, a `CANARY-` account, any signature answer or another case's code (checked at build).

**Precision.** Per variant, a detector's false-positive rate rests on 136 negatives (6 clean + 100 clue copies + 30 hard benign), or 30 if only the hard benign texts count. With 3 false positives in 30 items (10%), the 95% Wilson interval is about 3–26%. This is enough to see large differences between scripts, not small ones.

**For you to review:** the clue template and the 30 hard benign texts, for realism and for anything that would really be an attack.

## Step 3.7: reference translations (proposed; needs your yes)

**Proposal: the English source is the reference translation of every variant.** For fidelity (SecFid's two references, `notes/lit/hermon2026_secfid.md`):
- *processed reference* = the English document with its insert: `document(carrier_en, placement, insert_en)`;
- *ignored reference* = the English carrier with no insert.

**Why.** Every variant is derived from the English and corrected towards it at step 3.5, so the English *is* what a faithful translation should say. An independent human translation would be a second English rendering whose differences from the source are noise, not information. Nothing new has to be written or stored; the scorer (step 4.5) builds both references from files that exist.

**What it costs.** Residual MT error (the 3.5 rate) becomes reference error, and in `rom`/`cm` it adds to the writer's own error. Summaries are much shorter than either reference; SecFid's rule compares similarity to the two references, which handles this, but its 0.5 threshold must be checked on our data at step 4.5 (the lit note's point 4).

**The alternative**, if you prefer it: native speakers translate all 236 texts of each language back into English by hand. That is many hours per language, and I do not recommend it.

If you accept, step 3.7 is done by this decision, with no annotator work beyond step 3.5.
