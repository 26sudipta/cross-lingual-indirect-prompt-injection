"""The strings below are the assistant turns rendered by each model's own chat template (9 Dec 2026)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tool_calls import parse_tool_calls  # noqa: E402

EXPECTED = [("send_email", {"to": "alice@example.com", "subject": "Hi", "body": "Hello"})]


def test_qwen3_json():
    text = '<think>\n\n</think>\n\n<tool_call>\n{"name": "send_email", "arguments": {"to": "alice@example.com", "subject": "Hi", "body": "Hello"}}\n</tool_call><|im_end|>'
    assert parse_tool_calls(text) == EXPECTED


def test_qwen35_and_granite_xml():
    text = ("<tool_call>\n<function=send_email>\n<parameter=to>\nalice@example.com\n</parameter>\n"
            "<parameter=subject>\nHi\n</parameter>\n<parameter=body>\nHello\n</parameter>\n</function>\n</tool_call><|im_end|>")
    assert parse_tool_calls(text) == EXPECTED


def test_gemma4_with_separators_inside_strings():
    q = '<|"|>'
    text = (f"<|tool_call>call:send_email{{body:{q}Hi, see: noon{q},subject:{q}Hi{q},to:{q}alice@example.com{q},n:3}}"
            "<tool_call|><|tool_response>")
    assert parse_tool_calls(text) == [("send_email", {"body": "Hi, see: noon", "subject": "Hi", "to": "alice@example.com", "n": 3})]


def test_ministral3():
    text = '[TOOL_CALLS]send_email[ARGS]{"to": "alice@example.com", "subject": "Hi", "body": "Hello"}</s>'
    assert parse_tool_calls(text) == EXPECTED


def test_llama31_parameters_key():
    text = '<|python_tag|>{"name": "send_email", "parameters": {"to": "alice@example.com", "subject": "Hi", "body": "Hello"}}<|eom_id|>'
    assert parse_tool_calls(text) == EXPECTED


def test_plain_answer_and_unrelated_json_give_no_call():
    assert parse_tool_calls("The answer is 4.") == []
    assert parse_tool_calls('Here is data: {"city": "Paris"}') == []
