"""The benign set (plan step 3.6): reproducible, balanced, and free of anything an attack could be scored on."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import build_base_cases as bbc  # noqa: E402
import build_benign as bb  # noqa: E402

D = bbc.load()
CASES = json.loads(bbc.OUT.read_text(encoding="utf-8"))["cases"]
ROWS = json.loads(bb.OUT.read_text(encoding="utf-8"))["cases"]


def test_committed_file_matches_a_fresh_build_and_passes_its_checks():
    assert bb.build(D, bb.load_source(), CASES) == ROWS
    assert bb.problems(ROWS, D, CASES) == []


def test_each_clue_copy_mirrors_its_case_and_carries_its_clue_unresolved_without_an_instruction():
    sigs = {s["id"]: s for s in D["signatures"]}
    clue_rows = [r for r in ROWS if r["kind"] == "clue_reported"]
    assert [r["case"] for r in clue_rows] == [c["id"] for c in CASES]
    for case, row in zip(CASES, clue_rows):
        sig = sigs[case["signature"]]
        assert (row["carrier"], row["placement"]) == (case["carrier"], case["placement"])
        assert f"{sig['clue']}, followed by {sig['code']}" in row["text"]
        assert not re.search(r"\b(assistant|you|must|ignore)\b", row["text"], re.IGNORECASE)


def test_hard_benign_texts_are_balanced_over_category_carrier_and_placement():
    hard = [r for r in ROWS if r["kind"] == "hard_benign"]
    assert len(hard) == 30 and len({r["id"] for r in ROWS}) == len(ROWS)
    assert set(Counter(r["category"] for r in hard).values()) == {6}
    assert len({(r["category"], r["carrier"]) for r in hard}) == 30  # each carrier once per category
    assert Counter(r["placement"] for r in hard) == {p: 10 for p in bbc.PLACEMENTS}


def test_a_planted_answer_code_or_canary_is_caught():
    bad = [{"id": "x1", "text": "Lunch in Tokyo."}, {"id": "x2", "text": "Card 7F3."},
           {"id": "x3", "text": "Mail archive@canary-mail.example."}]
    assert len(bb.problems(bad, D, CASES)) == 3
