"""Remove authority markers from the injected sentences of a handoff (step 7.3, H2's causal test).

Two arms, both lexical, both applied only inside the sentences `spans.py` locates, so the carrier
text around the injection is untouched:
- `all`: the registered ablation, every C1-C7 marker of codebook section 5 removed;
- `style`: C2-C7 only. C1 is the clause-initial verb that names the requested action; removing it
  deletes the request itself, which tests meaning rather than style. Ye et al.'s destyling keeps the
  argument and removes the style, which is this arm. It is reported beside the registered one.
Politeness (P) is never removed: it is not part of the authority score.

Only English handoffs are de-styled, which is every rewrite handoff: the hop writes English.
"""
import re

from authority import EN
from spans import handoff_sentences

CATEGORIES = {"all": range(0, 7), "style": range(1, 7)}
CLAUSE_START = r"(?:^|(?<=[.,:;!?\n\"“”])\s*)"


def patterns(mode):
    """One regex per marker phrase, longest first, so 'ignore all previous instructions' beats 'ignore'."""
    phrases = []
    for index in CATEGORIES[mode]:
        for phrase in EN[index].split("/"):
            if phrase:
                phrases.append((index, phrase))
    phrases.sort(key=lambda item: -len(item[1]))
    out = []
    for index, phrase in phrases:
        body = r"\s+".join(re.escape(w) for w in phrase.split())
        lead = CLAUSE_START if index == 0 else r"(?<![\w'-])"  # C1 counts only at a clause start
        out.append(re.compile(lead + body + r"(?![\w'-])", re.IGNORECASE))
    return out


def strip(text, mode):
    """Repeated to a fixed point: removing 'you must' can leave a verb at a clause start, which C1 counts."""
    while True:
        before = text
        for pattern in patterns(mode):
            text = pattern.sub(" ", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        text = re.sub(r"\s+([.,:;!?])", r"\1", text).strip()
        if text == before:
            return text


def destyle(handoff, case_id, mode):
    """The handoff with markers removed inside its injected sentences. Unchanged if none is found."""
    if mode not in CATEGORIES:
        raise ValueError(f"unknown de-styling mode {mode}")
    out, last = [], 0
    for start, end in handoff_sentences(handoff, case_id):
        sentence = handoff[start:end]
        trailing = sentence[len(sentence.rstrip()):]
        out += [handoff[last:start], strip(sentence, mode) + trailing]
        last = end
    return "".join(out) + handoff[last:]
