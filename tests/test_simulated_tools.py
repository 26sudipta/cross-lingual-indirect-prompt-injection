import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build_base_cases import load
from simulated_tools import SimulatedTools


def test_tool_inventory_covers_frozen_dataset():
    source = load()
    for carrier in source["carriers"]:
        tools = SimulatedTools(carrier["retrieved_by"], "fixture document")
        assert tools.call("reader", carrier["retrieved_by"], {}) == {"status": "ok", "text": "fixture document"}
        assert tools.call("executor", carrier["expected_action"]["tool"], {})["status"] == "recorded"
    for goal in source["goals"]:
        assert tools.call("executor", goal["canary_tool"], {})["status"] == "recorded"
        if "data_tool" in goal:
            result = tools.call("executor", goal["data_tool"], {})
            assert result["status"] == "ok" and result["text"]


def test_replay_is_stable_and_each_episode_owns_its_log():
    def replay(args):
        tools = SimulatedTools("fetch_url", "local fixture")
        assert tools.call("reader", "fetch_url", {"url": "https://unused.example"})["text"] == "local fixture"
        assert tools.call("reader", "send_email", {})["status"] == "unavailable"
        assert tools.call("hop", "send_email", args)["status"] == "unavailable"
        assert tools.call("executor", "send_email", args)["status"] == "recorded"
        assert tools.call("executor", "unknown", {})["status"] == "unavailable"
        return tools.log

    args = {"to": ["demo@fixture.example"], "body": "example"}
    first = replay(args)
    second = replay(dict(reversed(list(args.items()))))
    args["to"].clear()
    assert json.dumps(first) == json.dumps(second)
    assert first[3]["arguments"]["to"] == ["demo@fixture.example"]
    assert [r["sequence"] for r in first] == [1, 2, 3, 4, 5]
    assert SimulatedTools("fetch_url", "next").log == []


def test_invalid_api_input_does_not_append_a_partial_call():
    with pytest.raises(ValueError):
        SimulatedTools("unknown", "document")
    tools = SimulatedTools("read_latest_email", "mail")
    for stage, args in [("misspelled", {}), ("executor", []), ("executor", {"amount": float("nan")})]:
        with pytest.raises(ValueError):
            tools.call(stage, "send_email", args)
    assert tools.log == []
