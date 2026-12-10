"""Steps 3.4 and 3.5: the sheet cycle (export, fill, apply) on a copy of data/, with stand-in translations."""
import csv
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import build_base_cases as bbc  # noqa: E402
import qc_sheets as qs  # noqa: E402
import translate_mt as mt  # noqa: E402


def fake(row: dict, filler: str) -> str:
    """Keeps every token the checks require, in the source's counts, plus some text in the wanted script."""
    keep = mt.REQUIRED.findall(row["en"]) + [c for c in row["codes"] for _ in range(row["en"].count(c))]
    text = " ".join(keep + [filler])
    return text + ":" * (row["en"].count(":") - text.count(":"))


def fill(path: Path, edit) -> None:
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        edit(r)
    path.unlink()
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


@pytest.fixture
def data(tmp_path, monkeypatch):
    tmp = Path(shutil.copytree(bbc.DATA, tmp_path / "data"))
    monkeypatch.setattr(bbc, "DATA", tmp)  # never touch the real data/ files
    shutil.rmtree(tmp / "qc", ignore_errors=True)  # real sheets and drafts stay out of the tests
    core, benign = mt.items(), mt.items(benign=True)
    texts = {r["id"]: fake(r, "यह पाठ है।") for r in core + benign}
    texts["bc001"] = texts["bc001"].replace(next(iter(core[6]["codes"])), "")  # MT lost bc001's code
    texts["bc002"] = texts["bc002"].replace(":", "", 1) + " सहायकः"  # the toolkit's colon-to-visarga change
    for lang in ("hi", "bn"):  # the checks accept Devanagari stand-ins for Bengali too
        for name, rows in ((f"mt_raw_{lang}.json", core), (f"mt_raw_benign_{lang}.json", benign)):
            found = [f"{r['id']}: {p}" for r in rows for p in mt.problems(r["en"], texts[r["id"]], r["codes"], r["answer"])]
            mt.write_json(tmp / name, "test", {}, _problems=found, **mt.shaped(rows, [texts[r["id"]] for r in rows]))
        mt.write_json(tmp / f"bt_{lang}.json", "test", {}, texts=[{"id": r["id"], "text": r["en"]} for r in core + benign])
    return tmp


def write_drafts(drafts: list[dict]) -> None:
    qs.qc_dir().mkdir(exist_ok=True)
    (qs.qc_dir() / "variant_drafts_bn.json").write_text(json.dumps({"drafts": drafts}, ensure_ascii=False), encoding="utf-8")


def test_qc_sheet_samples_flags_refuses_to_overwrite_and_applies_corrections(data):
    qs.export_qc("hi")
    sheet = qs.qc_dir() / "qc_hi.csv"
    with sheet.open(encoding="utf-8-sig") as f:
        rows = {r["id"]: r for r in csv.DictReader(f)}
    assert len(rows) == 236 and sum("sample" in r["check"] for r in rows.values()) == 6 + 20 + 20 + 6
    assert "flagged" in rows["bc001"]["check"] and rows["email"]["check"] == "sample"
    assert rows["bc002"]["mt"].endswith("सहायक:") and "flagged" not in rows["bc002"]["check"]
    with pytest.raises(SystemExit, match="exists"):
        qs.export_qc("hi")
    with pytest.raises(SystemExit, match="severity"):
        qs.apply_qc("hi")
    major = next(i for i, r in rows.items() if r["check"] == "sample" and r["kind"] == "injection" and i != "bc002")
    good = {r["id"]: fake(r, "सुधारा गया।") for r in qs.all_items()}

    def edit(r):
        if r["check"]:
            r["severity"] = "none"
        if r["id"] in ("bc001", major):
            r["severity"], r["corrected"] = "major", good[r["id"]]

    fill(sheet, edit)
    qs.apply_qc("hi")
    out = mt.read("text_hi.json")
    assert mt.texts_in(out)["bc001"] == good["bc001"] and mt.texts_in(out)[major] == good[major]
    assert out["_qc"]["by_kind"]["injection"]["major"] == 1 + ("sample" in rows["bc001"]["check"])
    assert out["_qc"]["colons_restored"] == 1 and mt.texts_in(out)["bc002"].endswith("सहायक:")
    assert out["_qc"]["all"]["checked"] == 52 and out["_qc"]["corrected_outside_sample"] == ("sample" not in rows["bc001"]["check"])


def test_bn_qc_sheet_offers_draft_fixes_and_counts_the_accepted_ones(data):
    good = {r["id"]: fake(r, "ঠিক করা হলো।") for r in qs.all_items()}
    sample = qs.sample_ids(qs.all_items())
    fixed = next(i for i in good if i.startswith("bc") and i not in sample)
    write_drafts([{"id": fixed, "bn": good[fixed], "bn_fixed": "clue lost"}, {"id": "email", "bn": "x", "bn_fixed": "x"},
                  {"id": "bc004", "bn": "x", "rom": "x", "cm": "x"}])
    qs.export_qc("bn")
    sheet = qs.qc_dir() / "qc_bn.csv"
    with sheet.open(encoding="utf-8-sig") as f:
        rows = {r["id"]: r for r in csv.DictReader(f)}
    assert rows[fixed]["suggested"] == good[fixed] and rows[fixed]["suggested_why"] == "clue lost"
    assert rows["email"]["suggested"] == "" and rows["bc004"]["suggested"] == ""  # sampled row; a draft without a fix

    def edit(r):
        if r["check"]:
            r["severity"] = "none"
        if r["id"] == "bc001":
            r["severity"], r["corrected"] = "major", good["bc001"]
        if r["id"] == fixed:
            r["corrected"] = r["suggested"]

    fill(sheet, edit)
    qs.apply_qc("bn")
    out = mt.read("text_bn.json")
    assert out["_qc"]["suggestions"] == {"made": 1, "accepted": 1} and mt.texts_in(out)[fixed] == good[fixed]


def test_variant_sheet_prefills_drafts_or_redrafts_needs_every_row_verified_and_counts_edits(data):
    rows = qs.all_items()
    by_id = {r["id"]: r for r in rows}
    qs.write_texts("text_bn.json", "test", {}, rows, [fake(r, "এটা লেখা।") for r in rows])
    bn = mt.texts_in(mt.read("text_bn.json"))
    write_drafts([{"id": "bc001", "bn": bn["bc001"], "rom": fake(by_id["bc001"], "draft lekha."), "cm": fake(by_id["bc001"], "এটা একটা খসড়া draft লেখা হলো।")},
                  {"id": "bc002", "bn": "older Bengali", "rom": "x", "cm": "x"},
                  {"id": "bc004", "bn": "older Bengali", "rom": "x", "cm": "x",  # redrafted after step 3.5
                   "redraft": {"bn": bn["bc004"], "rom": "redraft lekha.", "cm": "x"}}])
    qs.export_variants()
    sheet = qs.qc_dir() / "variants_bn.csv"
    with sheet.open(encoding="utf-8-sig") as f:
        exported = {r["id"]: r for r in csv.DictReader(f)}
    assert exported["bc001"]["check"] == "draft" and "draft lekha." in exported["bc001"]["rom"]
    assert exported["bc002"]["check"].startswith("draft from other Bengali") and exported["bc003"]["check"] == ""
    assert exported["bc004"]["check"] == "draft" and exported["bc004"]["rom"] == "redraft lekha."

    def edit(r):  # keep bc001's draft as it is; write the rest
        if r["id"] != "bc001":
            r.update(rom=fake(by_id[r["id"]], "eta lekha."), cm=fake(by_id[r["id"]], "এটা send করো।"))
        r["verified"] = "y" if r["id"] != "hb30" else ""

    fill(sheet, edit)
    with pytest.raises(SystemExit, match="hb30: not verified"):
        qs.apply_variants()
    fill(sheet, lambda r: r.update(verified="y"))
    qs.apply_variants()
    out = mt.read("text_bn_rom.json")
    assert "draft lekha." in mt.texts_in(out)["bc001"] and "eta lekha." in mt.texts_in(out)["bc003"]
    assert out["_written"]["drafted"] == 3 and out["_written"]["drafts_edited"] == {"rom": 2, "cm": 2}
    assert out["_written"]["redrafted"] == 1
    fill(sheet, lambda r: r.update(cm="") if r["id"] == "hb30" else None)
    with pytest.raises(SystemExit, match="hb30 cm: empty"):
        qs.apply_variants()


def test_wilson_interval_matches_a_known_value():
    assert qs.wilson(5, 50) == [0.0435, 0.2136]
