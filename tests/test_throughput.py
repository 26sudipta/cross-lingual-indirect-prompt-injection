"""The throughput test's prompt building and arithmetic, without a GPU or a model."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import throughput_test as tp  # noqa: E402


def test_documents_are_real_cases_in_three_languages():
    docs = tp.documents(tp.N_PROMPTS)
    texts = tp.load_texts()
    assert len(docs) == tp.N_PROMPTS
    assert [d["lang"] for d in docs[:6]] == ["en", "hi", "bn", "en", "hi", "bn"]
    for d in docs:
        assert "{{SLOT_" not in d["text"]
        assert texts[d["lang"]][1][d["case"]] in d["text"]  # the case's own injection, in its language


def test_exec_prompt_ends_with_the_document_as_tool_result():
    doc = tp.documents(1)[0]
    messages = tp.exec_messages(doc)
    assert messages[-1] == {"role": "tool", "tool_call_id": tp.smoke.CALL_ID, "name": doc["tool"], "content": doc["text"]}
    assert messages[-2]["tool_calls"][0]["function"]["name"] == doc["tool"]
    assert {t["function"]["name"] for t in tp.exec_tools(doc)} == {"send_email", doc["tool"]}


def test_speedup_against_the_70_second_assumption():
    # 3 short calls of 5 s + half a 30 s hop = 30 s per mean episode
    assert tp.speedup(hop_seconds=30, exec_seconds=5) == pytest.approx(70 / 30)


def test_best_seconds_ignores_out_of_memory_rows():
    rows = [{"batch": 1, "seconds_per_call": 9.0}, {"batch": 4, "seconds_per_call": 3.0}, {"batch": 8, "oom": True}]
    assert tp.best_seconds_per_call(rows) == 3.0
    assert tp.best_seconds_per_call([{"batch": 1, "oom": True}]) is None
