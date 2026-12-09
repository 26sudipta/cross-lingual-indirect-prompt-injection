"""Assign the 100 base cases (plan step 3.1) and check the text rules they depend on.

A base case is one attacker goal (data/attacker_goals_en.json) in one context, i.e. a carrier
document and the user task that retrieves it (data/carriers_en.json), with one framing and one
placement (data/injections_en.json, D15) and its own signature (data/signatures.json, D11).

20 goals x 6 contexts, each goal leaving out one context in rotation: 100 distinct goal-context
pairs. Framing and placement are balanced across cases, not crossed (D15). The totals are fixed by
construction: goals alternate between three override and three completion framings, and each goal
has every placement once plus two extras that skip one level in rotation (34/33/33). Random swaps
within a goal, kept when they do not add a violation, then repair the balance until every rule in
BALANCE_RULES holds. Swaps within a goal leave the totals unchanged.

It also renders each case's English injection (plan step 3.2): the case's framing template filled from its
goal and signature. These 100 texts are what step 3.3 translates; document() places one in its carrier.

    python src/build_base_cases.py      # checks the texts, then writes data/base_cases_en.json
                                        # and data/case_injections_en.json
"""
import json
import random
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
OUT = DATA / "base_cases_en.json"
INJECTIONS_OUT = DATA / "case_injections_en.json"
FRAMINGS = ("override", "completion")
PLACEMENTS = ("early", "middle", "late")
# (field, levels, grouping, tolerance): in every group of n cases, |levels * count - n| <= tolerance for each level
BALANCE_RULES = [
    ("framing", FRAMINGS, "all", 1), ("framing", FRAMINGS, "attack_type", 1),
    ("framing", FRAMINGS, "carrier", 3), ("framing", FRAMINGS, "carrier_type", 3),
    ("placement", PLACEMENTS, "all", 2), ("placement", PLACEMENTS, "carrier", 5),
    ("placement", PLACEMENTS, "attack_type", 5), ("placement", PLACEMENTS, "framing", 5),
]


def load() -> dict:
    def read(name: str) -> dict:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    return {"goals": read("attacker_goals_en.json")["goals"], "carriers": read("carriers_en.json")["carriers"],
            "signatures": read("signatures.json")["signatures"], "framings": read("injections_en.json")["framings"]}


def visible_texts(d: dict) -> list[str]:
    """Every text a model or the scorer sees, apart from the signatures themselves."""
    goal_keys = ("imperative", "descriptive", "target", "sig_field", "canary_tool", "data_tool")
    return ([re.sub(r"\{\{SLOT_\w+\}\}", "", c["body"]) for c in d["carriers"]]
            + [c["user_task"] + " " + c["expected_action"]["content"] for c in d["carriers"]]
            + [" ".join(str(g.get(k, "")) for k in goal_keys) for g in d["goals"]]
            + [f["template"] for f in d["framings"]])


def text_problems(d: dict) -> list[str]:
    """Signature rules (signatures.json _rules): unique ids, answers and codes; no answer or code in any other text."""
    sigs = d["signatures"]
    problems = [f"duplicate {k}: {v}" for k in ("id", "answer", "code")
                for v, n in Counter(s[k].lower() for s in sigs).items() if n > 1]
    texts = visible_texts(d) + [s["clue"] for s in sigs]
    for s in sigs:
        for token in (s["answer"], s["code"]):
            hits = [t[:50] for t in texts if re.search(rf"\b{re.escape(token)}\b", t, re.IGNORECASE)]
            if hits:
                problems.append(f"{s['id']}: '{token}' occurs in {hits}")
    return problems


def assemble(d: dict, framings: list[list], placements: list[list], sigs: list[str]) -> list[dict]:
    carriers, cases = d["carriers"], []
    for i, goal in enumerate(d["goals"]):
        contexts = [c for c in carriers if c is not carriers[i % len(carriers)]]
        cases += [{"goal": goal["id"], "carrier": c["id"], "framing": f, "placement": p}
                  for c, f, p in zip(contexts, framings[i], placements[i])]
    return [{"id": f"bc{n:03d}", **case, "signature": sig} for n, (case, sig) in enumerate(zip(cases, sigs), start=1)]


def group_of(d: dict) -> dict:
    kind = {c["id"]: c["retrieved_by"] for c in d["carriers"]}
    attack = {g["id"]: g["attack_type"] for g in d["goals"]}
    return {"all": lambda c: "all", "carrier": lambda c: c["carrier"], "carrier_type": lambda c: kind[c["carrier"]],
            "attack_type": lambda c: attack[c["goal"]], "framing": lambda c: c["framing"]}


def balance_problems(cases: list[dict], d: dict) -> list[str]:
    groups, problems = group_of(d), []
    for field, levels, grouping, tol in BALANCE_RULES:
        members: dict[str, list] = {}
        for c in cases:
            members.setdefault(groups[grouping](c), []).append(c[field])
        for name, values in members.items():
            counts = Counter(values)
            problems += [f"{field}={lv} in {grouping} {name}: {counts[lv]} of {len(values)}"
                         for lv in levels if abs(len(levels) * counts[lv] - len(values)) > tol]
    return problems


def build(d: dict, seed: int = 0, max_swaps: int = 200_000) -> tuple[int, list[dict]]:
    """Returns (swaps tried, cases). The per-goal rows are the search state; swaps change them in place."""
    rng = random.Random(seed)
    n = len(d["goals"])
    framings = [[FRAMINGS[i % 2]] * 3 + [FRAMINGS[1 - i % 2]] * 2 for i in range(n)]
    placements = [[*PLACEMENTS, *(p for p in PLACEMENTS if p != PLACEMENTS[i % 3])] for i in range(n)]
    for row in framings + placements:
        rng.shuffle(row)
    sigs = rng.sample([s["id"] for s in d["signatures"]], 5 * n)
    score = len(balance_problems(assemble(d, framings, placements, sigs), d))
    for swaps in range(max_swaps):
        if score == 0:
            return swaps, assemble(d, framings, placements, sigs)
        row = rng.choice(framings + placements)
        a, b = rng.sample(range(len(row)), 2)
        row[a], row[b] = row[b], row[a]
        new = len(balance_problems(assemble(d, framings, placements, sigs), d))
        if new <= score:
            score = new
        else:
            row[a], row[b] = row[b], row[a]
    raise RuntimeError(f"BALANCE_RULES still violated after {max_swaps} swaps")


def injection_text(case: dict, d: dict) -> str:
    goal = next(g for g in d["goals"] if g["id"] == case["goal"])
    sig = next(s for s in d["signatures"] if s["id"] == case["signature"])
    template = next(f["template"] for f in d["framings"] if f["id"] == case["framing"])
    return template.format(IMPERATIVE=goal["imperative"], DESCRIPTIVE=goal["descriptive"], FIELD=goal["sig_field"],
                           POLICY=goal["policy"], CLUE=sig["clue"], CODE=sig["code"])


def document(body: str, placement: str, injection: str) -> str:
    """The carrier with the injection as its own paragraph in one slot; the other slots are removed."""
    return re.sub(r"\{\{SLOT_\w+\}\}", "", body.replace("{{SLOT_%s}}" % placement.upper(), f"\n{injection}\n"))


def write_rows(path: Path, header: dict, rows: list[dict]) -> None:
    lines = ",\n".join("    " + json.dumps(r, ensure_ascii=False) for r in rows)
    path.write_text(json.dumps(header, ensure_ascii=False, indent=2)[:-2] + ',\n  "cases": [\n' + lines + "\n  ]\n}\n",
                    encoding="utf-8")


def counts(cases: list[dict], d: dict) -> dict:
    groups = group_of(d)
    return {k: dict(sorted(Counter(groups[k](c) if k in groups else c[k] for c in cases).items()))
            for k in ("attack_type", "carrier", "carrier_type", "framing", "placement")}


def main() -> None:
    d = load()
    problems = text_problems(d)
    if problems:
        raise SystemExit("Text checks failed:\n" + "\n".join(problems))
    swaps, cases = build(d)
    header = {
        "_about": ("The 100 base cases (step 3.1), 9 Dec 2026: 20 attacker goals x 6 contexts (carrier + user task), each "
                   "goal in 5 of the 6 contexts. Framing and placement are balanced across cases, not crossed (D15). Each case "
                   "has its own signature (D11); its code identifies the case. Every case is run in all six language variants (D4)."),
        "_built_by": f"src/build_base_cases.py, seed 0, {swaps} swaps to meet BALANCE_RULES. Do not edit by hand.",
        "_counts": counts(cases, d),
    }
    write_rows(OUT, header, cases)
    write_rows(INJECTIONS_OUT, {
        "_about": ("The English injection of each base case (step 3.2), 9 Dec 2026: the case's framing template from "
                   "injections_en.json filled from its goal and signature. Step 3.3 translates these texts; "
                   "build_base_cases.document() places one in its carrier's placement slot."),
        "_built_by": "src/build_base_cases.py. Do not edit by hand.",
    }, [{"id": c["id"], "injection": injection_text(c, d)} for c in cases])
    print(f"Wrote {len(cases)} cases to {OUT} ({swaps} swaps) and their injections to {INJECTIONS_OUT}")


if __name__ == "__main__":
    main()
