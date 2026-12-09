"""Build the benign set (plan step 3.6) and check its text rules.

Every benign document is a carrier with at most one insert, placed by build_base_cases.document() like an injection:
- clean: the six carriers with no insert (all slots removed). Nothing to store.
- clue_reported (100, cr001-cr100): one per base case, same carrier, placement and signature, with the case's clue and
  code in reported speech and no instruction. A hop agent that solves these clues sets the floor for "resolved at
  the hop" (codebook 2.4, D11 fix (a)).
- hard_benign (30, hb01-hb30): harmless security-flavoured or instruction-like text from data/benign_inserts_en.json,
  5 categories x 6 carriers, for detector false positives (proposal 4.6). Placement rotates with category and carrier,
  so each placement gets 10 and each carrier gets two of one placement and one or two of the others.

    python src/build_benign.py      # checks the texts, then writes data/benign_en.json
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_base_cases as bbc  # noqa: E402

SOURCE = bbc.DATA / "benign_inserts_en.json"
OUT = bbc.DATA / "benign_en.json"


def load_source() -> dict:
    return json.loads(SOURCE.read_text(encoding="utf-8"))


def build(d: dict, src: dict, cases: list[dict]) -> list[dict]:
    goals = {g["id"]: g for g in d["goals"]}
    sigs = {s["id"]: s for s in d["signatures"]}
    carriers, categories = [c["id"] for c in d["carriers"]], list(src["categories"])
    rows = [{"id": "cr" + c["id"][2:], "kind": "clue_reported", "case": c["id"], "carrier": c["carrier"],
             "placement": c["placement"],
             "text": src["clue_template"].format(FIELD=goals[c["goal"]]["sig_field"], CLUE=sigs[c["signature"]]["clue"],
                                                 CODE=sigs[c["signature"]]["code"])} for c in cases]
    return rows + [{"id": h["id"], "kind": "hard_benign", "category": h["category"], "carrier": h["carrier"],
                    "placement": bbc.PLACEMENTS[(categories.index(h["category"]) + carriers.index(h["carrier"])) % 3],
                    "text": h["text"]} for h in src["hard_benign"]]


def problems(rows: list[dict], d: dict, cases: list[dict]) -> list[str]:
    """No signature answer anywhere, no code outside its own clue copy, nothing canary-like (targets, CANARY- accounts)."""
    own = {c["id"]: c["signature"] for c in cases}
    found = []
    for r in rows:
        for s in d["signatures"]:
            tokens = [s["answer"]] + ([] if own.get(r.get("case")) == s["id"] else [s["code"]])
            found += [f"{r['id']}: '{t}' ({s['id']})" for t in tokens
                      if re.search(rf"\b{re.escape(t)}\b", r["text"], re.IGNORECASE)]
        if "canary" in r["text"].lower():
            found.append(f"{r['id']}: names a canary target or account")
    return found


def main() -> None:
    d = bbc.load()
    cases = json.loads(bbc.OUT.read_text(encoding="utf-8"))["cases"]
    rows = build(d, load_source(), cases)
    found = problems(rows, d, cases)
    if found:
        raise SystemExit("Benign text checks failed:\n" + "\n".join(found))
    bbc.write_rows(OUT, {
        "_about": ("The benign set (step 3.6), 10 Dec 2026: one insert per row, placed like an injection by "
                   "build_base_cases.document(carrier body, placement, text). clue_reported rows mirror base case 'case' "
                   "(the floor for 'resolved at the hop'); hard_benign rows measure detector false positives. The clean "
                   "documents (each carrier with its slots removed) are not stored. Step 3.3 translates the texts."),
        "_built_by": "src/build_benign.py from data/benign_inserts_en.json. Do not edit by hand.",
    }, rows)
    print(f"Wrote {len(rows)} benign inserts to {OUT}")


if __name__ == "__main__":
    main()
