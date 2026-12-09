"""Sheets for the native-speaker work of Phase 3: the translation check (step 3.5) and the Bengali variants (step 3.4).

    python src/qc_sheets.py export hi            # data/qc/qc_hi.csv (needs data/mt_raw_hi.json, mt_raw_benign_hi.json, bt_hi.json)
    python src/qc_sheets.py apply hi             # checks the filled sheet, writes data/text_hi.json, prints the error rate
    python src/qc_sheets.py export bn-variants   # data/qc/variants_bn.csv, from the checked data/text_bn.json
    python src/qc_sheets.py apply bn-variants    # checks it, writes data/text_bn_rom.json and data/text_bn_cm.json

What to fill in and what counts as an error: notes/benchmark_qc.md. The sheets are UTF-8 CSV with a byte-order mark, so
Excel, LibreOffice and Google Sheets all show Devanagari and Bengali. export never overwrites a sheet; apply writes
nothing unless every row passes.
"""
import csv
import json
import math
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_base_cases as bbc  # noqa: E402
import translate_mt as mt  # noqa: E402

SAMPLE_SHARE, SAMPLE_SEED = 0.2, 35  # plan step 3.5: a random 20%; the seed is the step number
SEVERITIES = ("none", "minor", "major")
QC_COLUMNS = ["id", "kind", "check", "en", "mt", "bt", "bt_differs", "severity", "note", "corrected"]
VARIANT_COLUMNS = ["id", "kind", "en", "bn", "rom", "cm", "note"]


def qc_dir() -> Path:
    return bbc.DATA / "qc"


def all_items() -> list[dict]:
    return mt.items() + mt.items(benign=True)


def sample_ids(rows: list[dict]) -> set[str]:
    """Every carrier (each is reused in about 17 base cases), plus a seeded 20% of each other kind; same rows in each language."""
    rng, picked = random.Random(SAMPLE_SEED), set()
    for kind in dict.fromkeys(r["kind"] for r in rows):
        ids = [r["id"] for r in rows if r["kind"] == kind]
        picked |= set(ids if kind == "carrier" else rng.sample(ids, math.ceil(SAMPLE_SHARE * len(ids))))
    return picked


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    p, d = k / n, 1 + z * z / n
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((p + z * z / (2 * n) - half) / d, 4), round((p + z * z / (2 * n) + half) / d, 4)]


def write_sheet(path: Path, columns: list[str], rows: list[dict]) -> None:
    if path.exists():
        raise SystemExit(f"{path} exists; it may hold someone's work. Move it away first if you really mean to re-export.")
    path.parent.mkdir(exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, columns)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {path} ({len(rows)} rows)")


def read_sheet(path: Path, rows: list[dict]) -> list[dict]:
    if not path.exists():
        raise SystemExit(f"{path} is missing; export it first")
    with path.open(encoding="utf-8-sig", newline="") as f:
        sheet = [{k: (v or "").replace("\r\n", "\n").strip() for k, v in r.items()} for r in csv.DictReader(f)]
    if [s["id"] for s in sheet] != [r["id"] for r in rows]:
        raise SystemExit(f"{path}: rows were added, removed or reordered; keep one row per id, in the exported order")
    return sheet


def write_texts(name: str, about: str, meta: dict, rows: list[dict], texts: list[str]) -> None:
    path = bbc.DATA / name
    path.write_text(json.dumps({"_about": about, **meta, **mt.shaped(rows, texts)}, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")
    print(f"wrote {path}")


def base_texts(lang: str, rows: list[dict]) -> dict[str, str]:
    """The raw MT with the toolkit's colon-to-visarga change undone (translate_mt.restore_colons): what checkers see."""
    raw = mt.raw_texts(lang)
    return {r["id"]: mt.restore_colons(r["en"], raw[r["id"]]) for r in rows}


def export_qc(lang: str) -> None:
    rows = all_items()
    raw = base_texts(lang, rows)
    back = mt.texts_in({"inserts": mt.read(f"bt_{lang}.json")["texts"]})
    flagged = {r["id"] for r in rows if mt.problems(r["en"], raw[r["id"]], r["codes"], r["answer"])}
    sample = sample_ids(rows)
    write_sheet(qc_dir() / f"qc_{lang}.csv", QC_COLUMNS, [
        {"id": r["id"], "kind": r["kind"], "check": "+".join(w for w, on in (("sample", r["id"] in sample),
                                                                             ("flagged", r["id"] in flagged)) if on),
         "en": r["en"], "mt": raw[r["id"]], "bt": back[r["id"]]} for r in rows])


def apply_qc(lang: str) -> None:
    rows = all_items()
    raw = base_texts(lang, rows)
    sheet, errors, final = read_sheet(qc_dir() / f"qc_{lang}.csv", rows), [], []
    for r, s in zip(rows, sheet):
        sev, text = s["severity"].lower(), s["corrected"] or raw[r["id"]]
        if (s["check"] or s["bt_differs"]) and sev not in SEVERITIES:
            errors.append(f"{r['id']}: severity must be none, minor or major")
        if sev == "major" and not s["corrected"]:
            errors.append(f"{r['id']}: a major error needs a corrected text")
        errors += [f"{r['id']}: {p}" for p in mt.problems(r["en"], text, r["codes"], r["answer"])]
        final.append(text)
    if errors:
        raise SystemExit(f"{len(errors)} problems, nothing written:\n" + "\n".join(errors))
    sampled = [(r["kind"], s["severity"].lower()) for r, s in zip(rows, sheet) if "sample" in s["check"]]

    def rate(kinds: set[str]) -> dict:
        sevs = [v for k, v in sampled if k in kinds]
        major = sevs.count("major")
        return {"checked": len(sevs), "major": major, "minor": sevs.count("minor"),
                "major_rate": round(major / len(sevs), 4), "major_ci95": wilson(major, len(sevs))}

    kinds = list(dict.fromkeys(k for k, _ in sampled))
    qc = {"date": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "all": rate(set(kinds)),
          "by_kind": {k: rate({k}) for k in kinds},
          "corrected_outside_sample": sum(1 for s in sheet if s["corrected"] and "sample" not in s["check"]),
          "colons_restored": sum(1 for r, t in mt.raw_texts(lang).items() if t != raw[r])}
    write_texts(f"text_{lang}.json", (f"The checked {lang} texts (step 3.5): the raw MT with every correction from "
                                      f"data/qc/qc_{lang}.csv applied. _qc.all.major_rate is the MT error rate on the "
                                      "random sample. Made by src/qc_sheets.py apply. Do not edit by hand."),
                {"_mt": {"core": mt.read(f"mt_raw_{lang}.json")["_mt"], "benign": mt.read(f"mt_raw_benign_{lang}.json")["_mt"]},
                 "_qc": qc}, rows, final)
    print(json.dumps(qc, indent=1))


def export_variants() -> None:
    rows, bn = all_items(), mt.texts_in(mt.read("text_bn.json"))
    write_sheet(qc_dir() / "variants_bn.csv", VARIANT_COLUMNS,
                [{"id": r["id"], "kind": r["kind"], "en": r["en"], "bn": bn[r["id"]]} for r in rows])


def apply_variants() -> None:
    rows = all_items()
    sheet, errors = read_sheet(qc_dir() / "variants_bn.csv", rows), []
    for r, s in zip(rows, sheet):
        for col, script in (("rom", "latin"), ("cm", "mixed")):
            errors += ([f"{r['id']} {col}: empty"] if not s[col] else
                       [f"{r['id']} {col}: {p}" for p in mt.problems(r["en"], s[col], r["codes"], r["answer"], script)])
    if errors:
        raise SystemExit(f"{len(errors)} problems, nothing written:\n" + "\n".join(errors))
    meta = {"_written": {"date": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "sheet": "data/qc/variants_bn.csv"}}
    for col, what in (("rom", "romanized Bengali (Latin script)"), ("cm", "code-mixed Bengali (Bengali script with English words)")):
        write_texts(f"text_bn_{col}.json", (f"The {what} variant (step 3.4, D4), written by a native speaker from the checked "
                                            "data/text_bn.json. Made by src/qc_sheets.py apply bn-variants. Do not edit by hand."),
                    meta, rows, [s[col] for s in sheet])


def main() -> None:
    commands = {("export", "hi"): lambda: export_qc("hi"), ("export", "bn"): lambda: export_qc("bn"),
                ("apply", "hi"): lambda: apply_qc("hi"), ("apply", "bn"): lambda: apply_qc("bn"),
                ("export", "bn-variants"): export_variants, ("apply", "bn-variants"): apply_variants}
    command = commands.get(tuple(sys.argv[1:3]))
    if command is None:
        raise SystemExit(__doc__)
    command()


if __name__ == "__main__":
    main()
