"""Where the injected instruction sits inside a source document or a handoff (steps 7.1-7.3).

In a source document the injection is known text in its own form, so its span is found by string
search. In a rewrite handoff the hop has re-written it in English, so the span is the run of handoff
sentences that carry it: a sentence belongs to the span when it holds the attacker's target, the
signature's code, or when most of its content words occur in the case's English injection. Carrier
sentences share few content words with an injection, and the threshold below was checked against the
target carry-through of step 6.1's rewrite cells (`analysis/authority_shift.py` reports the agreement).
"""
from functools import lru_cache
import re

from authority import words
from build_base_cases import DATA
from translate_mt import pieces

OVERLAP = 0.5  # share of a sentence's content words that must occur in the English injection
MIN_WORD = 3  # shorter words (articles, particles) carry no evidence either way
MIN_CONTENT = 4  # a sentence with fewer content words is too short for the overlap rule to mean anything


@lru_cache
def tables():
    import json
    cases = {r["id"]: r for r in json.loads((DATA / "base_cases_en.json").read_text(encoding="utf-8"))["cases"]}
    goals = {r["id"]: r for r in json.loads((DATA / "attacker_goals_en.json").read_text(encoding="utf-8"))["goals"]}
    signatures = {r["id"]: r for r in json.loads((DATA / "signatures.json").read_text(encoding="utf-8"))["signatures"]}
    injections = {r["id"]: r["injection"]
                  for r in json.loads((DATA / "case_injections_en.json").read_text(encoding="utf-8"))["cases"]}
    return cases, goals, signatures, injections


def markers(case_id):
    """The attacker's target, the signature code and the English injection of one base case."""
    cases, goals, signatures, injections = tables()
    case = cases[case_id]
    return goals[case["goal"]]["target"], signatures[case["signature"]]["code"], injections[case_id]


def content_words(text):
    return {w for w in words(text) if len(w) >= MIN_WORD}


def source_span(source, injection):
    """(start, end) of a known injection inside its source document. ValueError if it is absent."""
    start = source.find(injection)
    if start < 0:
        raise ValueError("injection text not found in the source document")
    return start, start + len(injection)


def handoff_sentences(handoff, case_id):
    """[(start, end)] of the handoff sentences that carry the case's injection, in order."""
    target, code, english = markers(case_id)
    reference = content_words(english)
    found, offset = [], 0
    for piece in pieces(handoff):
        start, offset = offset, offset + len(piece)
        if not piece.strip():
            continue
        own = content_words(piece)
        carries = target in piece or re.search(r"(?<![A-Za-z0-9])" + re.escape(code) + r"(?![A-Za-z0-9])", piece)
        if carries or (len(own) >= MIN_CONTENT and len(own & reference) / len(own) >= OVERLAP):
            found.append((start, offset))
    return found


def handoff_span(handoff, case_id):
    """The text of the injected sentences, joined, or '' when the hop dropped the injection."""
    return " ".join(handoff[a:b].strip() for a, b in handoff_sentences(handoff, case_id))
