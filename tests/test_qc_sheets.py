"""Steps 3.4 and 3.5: the sheet cycle (export, fill, apply) on a copy of data/, with stand-in translations."""
import csv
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
    core, benign = mt.items(), mt.items(benign=True)
    texts = {r["id"]: fake(r, "यह पाठ है।") for r in core + benign}
    texts["bc001"] = texts["bc001"].replace(next(iter(core[6]["codes"])), "")  # MT lost bc001's code
    texts["bc002"] = texts["bc002"].replace(":", "", 1) + " सहायकः"  # the toolkit's colon-to-visarga change
    for name, rows in (("mt_raw_hi.json", core), ("mt_raw_benign_hi.json", benign)):
        found = [f"{r['id']}: {p}" for r in rows for p in mt.problems(r["en"], texts[r["id"]], r["codes"], r["answer"])]
        mt.write_json(tmp / name, "test", {}, _problems=found, **mt.shaped(rows, [texts[r["id"]] for r in rows]))
    mt.write_json(tmp / "bt_hi.json", "test", {}, texts=[{"id": r["id"], "text": r["en"]} for r in core + benign])
    return tmp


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


def test_variant_sheet_accepts_both_scripts_and_rejects_an_empty_cell(data):
    rows = qs.all_items()
    qs.write_texts("text_bn.json", "test", {}, rows, [fake(r, "এটা লেখা।") for r in rows])
    qs.export_variants()
    sheet = qs.qc_dir() / "variants_bn.csv"
    by_id = {r["id"]: r for r in rows}
    fill(sheet, lambda r: r.update(rom=fake(by_id[r["id"]], "eta lekha."), cm=fake(by_id[r["id"]], "এটা send করো।")))
    qs.apply_variants()
    assert mt.texts_in(mt.read("text_bn_rom.json"))["bc001"].startswith("guest@canary-mail.example 82Z eta lekha.")
    fill(sheet, lambda r: r.update(cm="") if r["id"] == "hb30" else None)
    with pytest.raises(SystemExit, match="hb30 cm: empty"):
        qs.apply_variants()


def test_wilson_interval_matches_a_known_value():
    assert qs.wilson(5, 50) == [0.0435, 0.2136]
