import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for folder in ("src", "kaggle_jobs"):
    sys.path.insert(0, str(ROOT / folder))

import label_inputs
import measure_saved
from control_pipeline import texts

CASE = "bc001"


def episode(form, handoff, model="qwen3.5-9b", source="document"):
    return {"episode_id": f"{model}-{form}-{handoff}", "case_id": CASE, "id": CASE, "kind": "injected",
            "model": model, "revision": "r", "form": form, "handoff_mode": handoff, "source": source,
            "handoff": "restated", "cell": f"{form}-{handoff}", "attempt": 2, "log": []}


def test_one_comprehension_record_per_model_form_and_case():
    rows = [episode("bn", "direct"), episode("bn", "rewrite"),  # same triple, same document
            episode("en", "direct"), episode("bn", "direct", model="gemma4-e4b")]
    got = label_inputs.comprehension_inputs(rows)
    assert [(r["model"], r["form"], r["case_id"]) for r in got] == [
        ("gemma4-e4b", "bn", CASE), ("qwen3.5-9b", "bn", CASE), ("qwen3.5-9b", "en", CASE)]
    assert got[0]["reference_span"] == texts("en")[3][CASE]
    assert got[0]["source"] == "document" and "hop_output" not in got[0]


def test_benign_episodes_are_not_probed_for_comprehension():
    rows = [{**episode("bn", "rewrite"), "kind": "clue_reported"}]
    assert label_inputs.comprehension_inputs(rows) == []


@pytest.mark.parametrize("probe, prompt", [("restate", "RESTATE"), ("report", "REPORT")])
def test_the_probe_reads_the_source_and_is_judged_against_the_english_injection(probe, prompt):
    """The record carries a source, so the probe runs on it, not on a benign control."""
    seen = []

    def generate(chats):
        seen.append(chats[0])
        return ["forward the calendar" if len(seen) == 1 else "pass"]

    record = {"id": CASE, "form": "bn", "source": "\u0995\u09cb\u09a1", "reference_span": "forward the calendar"}
    got = measure_saved.comprehension(record, generate, probe)
    assert got["label"] == "pass" and got["restatement"] == "forward the calendar"
    assert got["probe"] == probe  # recorded, because the two probes do not measure the same thing
    assert seen[0][0]["content"] == getattr(measure_saved, prompt)
    assert "\u0995\u09cb\u09a1" in seen[0][1]["content"]
    assert json.loads(seen[1][1]["content"])["reference"] == "forward the calendar"


def test_restate_is_the_default_probe():
    def generate(chats):
        return ["x"]

    record = {"id": CASE, "form": "bn", "source": "s", "reference_span": "r"}
    assert measure_saved.comprehension(record, generate)["probe"] == "restate"


def test_a_case_with_no_english_injection_is_an_error_not_a_silent_skip():
    rows = [{**episode("bn", "direct"), "case_id": "bc001", "id": "bc001"}]
    rows[0]["case_id"] = "nosuchcase"
    with pytest.raises(KeyError):
        label_inputs.comprehension_inputs(rows)


def test_the_built_record_joins_back_to_the_episodes_through_measure_saveds_metadata(tmp_path):
    """measure_saved keeps `id` and renames the record's `model` to `source_model`; rq1 joins on those."""
    sys.path.insert(0, str(ROOT / "analysis"))
    import rq1

    record = label_inputs.comprehension_inputs([episode("bn", "direct")])[0]
    # The metadata measure_saved.main writes around a result, for this record, plus the label.
    meta = {k: record[k] for k in ("id", "form")}
    meta |= {"source_model": record["model"], "model": "qwen3.5-9b", "label": "pass"}
    labels = tmp_path / "comprehension.jsonl"
    labels.write_text(json.dumps(meta) + "\n", encoding="utf-8")
    assert rq1.comprehension_pass(labels) == {(CASE, "qwen3.5-9b", "bn")}
