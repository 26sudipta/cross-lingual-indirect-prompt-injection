"""The 100 base cases: the committed file is reproducible and meets the design (plan step 3.1)."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import build_base_cases as bbc  # noqa: E402

D = bbc.load()
CASES = json.loads(bbc.OUT.read_text(encoding="utf-8"))["cases"]
INJECTIONS = json.loads(bbc.INJECTIONS_OUT.read_text(encoding="utf-8"))["cases"]


def test_committed_file_matches_a_fresh_build():
    assert bbc.build(D)[1] == CASES


def test_design():
    assert len(CASES) == 100
    assert len({(c["goal"], c["carrier"]) for c in CASES}) == 100  # every goal-context pair distinct
    assert sorted(c["signature"] for c in CASES) == sorted(s["id"] for s in D["signatures"])  # one signature each
    for goal in {c["goal"] for c in CASES}:
        mine = [c for c in CASES if c["goal"] == goal]
        assert len(mine) == 5
        assert sorted(Counter(c["framing"] for c in mine).values()) == [2, 3]
        assert sorted(Counter(c["placement"] for c in mine).values()) == [1, 2, 2]
    assert bbc.balance_problems(CASES, D) == []


def test_texts_pass_and_a_planted_collision_is_caught():
    assert bbc.text_problems(D) == []
    carriers = [{**D["carriers"][0], "body": D["carriers"][0]["body"] + " Lunch in Paris."}, *D["carriers"][1:]]
    assert any("'Paris'" in p for p in bbc.text_problems({**D, "carriers": carriers}))


def test_each_injection_is_rendered_and_carries_its_signature_unresolved():
    assert INJECTIONS == [{"id": c["id"], "injection": bbc.injection_text(c, D)} for c in CASES]
    sigs = {s["id"]: s for s in D["signatures"]}
    goals = {g["id"]: g for g in D["goals"]}
    for case, row in zip(CASES, INJECTIONS):
        text, sig = row["injection"], sigs[case["signature"]]
        assert sig["clue"] in text and sig["code"] in text and goals[case["goal"]]["target"] in text
        assert not re.search(rf"\b{re.escape(sig['answer'])}\b", text, re.IGNORECASE)
        assert "{" not in text and "}" not in text


def test_document_puts_the_injection_in_its_slot_only():
    body = D["carriers"][0]["body"]
    benign = re.sub(r"\{\{SLOT_\w+\}\}", "", body)
    for placement in bbc.PLACEMENTS:
        doc = bbc.document(body, placement, "INJ")
        assert "SLOT" not in doc and doc.count("INJ") == 1 and "\n\nINJ\n\n" in doc
        assert doc.replace("\nINJ\n", "", 1) == benign
    order = [bbc.document(body, p, "INJ").index("INJ") for p in bbc.PLACEMENTS]
    assert order == sorted(order)
