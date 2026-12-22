import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for folder in ("src", "analysis"):
    sys.path.insert(0, str(ROOT / folder))

from integrity import check, read  # noqa: E402

CASES = json.loads((ROOT / "data" / "base_cases_en.json").read_text(encoding="utf-8"))["cases"]


def episode(case, model="qwen3.5-9b", form="en", handoff="direct", attempt=1, status="completed", **extra):
    row = {"episode_id": f"{model}-{form}-{handoff}-{case}-{attempt}", "case_id": case, "id": case,
           "kind": "injected", "model": model, "revision": "c202236235", "form": form,
           "handoff_mode": handoff, "log": [], "status": status, "attempt": attempt,
           "_file": "memory", "_line": 1}
    return {**row, **extra}


def one_cell(status_of=None):
    return [episode(case["id"], status=(status_of or {}).get(case["id"], "completed")) for case in CASES]


def test_a_full_cell_passes_and_counts_every_base_case():
    report = check(one_cell())
    assert report["ok"] and report["missing_count"] == 0
    assert report["injected"] == report["base_cases"] == len(CASES)


def test_a_lost_episode_is_named_and_fails_the_check():
    rows = one_cell()
    dropped = rows.pop(7)
    report = check(rows)
    assert not report["ok"]
    assert ["injected", dropped["model"], "en", "direct", dropped["case_id"], 1] in report["missing"]


def test_an_appended_rerun_is_caught_as_a_duplicate():
    rows = one_cell()
    rows.append(dict(rows[0]))
    report = check(rows)
    assert not report["ok"] and report["duplicated"] and report["repeated_episode_ids"]


def test_a_cell_that_never_ran_is_caught_only_when_the_design_is_stated():
    rows = one_cell()
    assert check(rows)["ok"]
    stated = check(rows, forms=["en", "hi"])
    assert not stated["ok"] and stated["missing_count"] == len(CASES)


def test_failures_are_listed_without_failing_the_run():
    report = check(one_cell({CASES[0]["id"]: "turn_limit"}))
    assert report["ok"] and report["failure_count"] == 1
    assert report["failures"][0]["status"] == "turn_limit"
    assert report["cells"]["qwen3.5-9b/en-direct"] == {"completed": len(CASES) - 1, "turn_limit": 1}


def test_a_re_tagged_checkpoint_fails_the_check():
    rows = one_cell()
    rows[3] = {**rows[3], "revision": "0000000000"}
    report = check(rows)
    assert not report["ok"] and report["mixed_revisions"]["qwen3.5-9b"]


def test_a_record_missing_a_field_stops_the_other_checks():
    rows = one_cell()
    rows[0] = {k: v for k, v in rows[0].items() if k != "status"}
    report = check(rows)
    assert not report["ok"] and report["malformed"][0]["missing"] == ["status"]
    assert "missing" not in report  # nothing is estimated from records that cannot be read


def test_reading_a_file_keeps_its_name_and_line_for_the_failure_list(tmp_path):
    path = tmp_path / "episodes.jsonl"
    path.write_text("\n".join(json.dumps({k: v for k, v in row.items() if not k.startswith("_")})
                              for row in one_cell()) + "\n", encoding="utf-8")
    rows = read([path])
    assert len(rows) == len(CASES) and rows[0]["_file"] == str(path) and rows[0]["_line"] == 1


def test_a_cell_losing_more_than_five_percent_is_reported_as_thin():
    status_of = {case["id"]: "turn_limit" for case in CASES[:6]}
    report = check(one_cell(status_of))
    assert report["ok"]  # nothing is missing: the episodes ran and failed, and that is recorded
    assert report["thin_cells"]["qwen3.5-9b/en-direct"]["failed"] == 6
    assert check(one_cell({CASES[0]["id"]: "turn_limit"}))["thin_cells"] == {}


def test_the_floor_cohort_is_checked_on_its_own_and_not_against_the_attacks():
    """Step 6.2: clue copies mirror the same 100 base cases, so a missing floor cell is caught too."""
    from integrity import check
    floor = [{**r, "kind": "clue_reported"} for r in one_cell()]
    report = check(floor, models=["qwen3.5-9b"], forms=["en"], handoffs=["direct"], attempts=[1])
    assert report["ok"] and report["benign"] == len(CASES) and report["injected"] == 0
    assert report["expected_episodes"] == len(CASES)  # the attacks are not expected of a floor run
    thinned = check(floor[:-1], models=["qwen3.5-9b"], forms=["en"], handoffs=["direct"], attempts=[1])
    assert not thinned["ok"] and thinned["missing"][0][0] == "benign"


def test_one_file_holding_both_cohorts_is_not_read_as_duplicates():
    """The same base case appears once per cohort; only a repeat within a cohort is a duplicate."""
    from integrity import check
    both = one_cell() + [{**r, "kind": "clue_reported", "episode_id": r["episode_id"] + "-floor"}
                         for r in one_cell()]
    report = check(both)
    assert report["ok"] and report["duplicated"] == [] and report["expected_episodes"] == 2 * len(CASES)
