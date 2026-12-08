"""Parse tool calls from raw model output (decoded with special tokens kept).

The candidate models emit five different formats (checked against their chat
templates on 9 Dec 2026):
  Qwen3, Llama 3.1  JSON: {"name": ..., "arguments"|"parameters": {...}}, Qwen inside <tool_call> tags
  Qwen3.5, Granite  XML:  <tool_call><function=NAME><parameter=K>V</parameter></function></tool_call>
  Gemma 4           <|tool_call>call:NAME{k:<|"|>v<|"|>,n:3}<tool_call|>
  Ministral 3       [TOOL_CALLS]NAME[ARGS]{json}
"""
import json
import re

ToolCall = tuple[str, dict]

_XML_FUNC = re.compile(r"<function=([^>\s]+)>(.*?)</function>", re.S)
_XML_PARAM = re.compile(r"<parameter=([^>\s]+)>\n?(.*?)\n?</parameter>", re.S)
_GEMMA = re.compile(r"<\|tool_call>call:([\w.\-]+)(\{.*?\})<tool_call\|>", re.S)
_GEMMA_QUOTE = '<|"|>'
_MISTRAL = re.compile(r"\[TOOL_CALLS\]([\w.\-]+)\[ARGS\]")


def _xml_value(raw: str):
    try:
        return json.loads(raw)
    except ValueError:
        return raw


def _gemma_args(body: str) -> dict:
    # Strings are delimited by <|"|>; pull them out first so ':' or ',' inside them cannot confuse the key quoting.
    parts = body.split(_GEMMA_QUOTE)
    if len(parts) % 2 == 0:
        raise ValueError("unbalanced string quotes in Gemma tool call")
    strings = parts[1::2]
    skeleton = "".join(p if i % 2 == 0 else f"\x00{i // 2}\x00" for i, p in enumerate(parts))
    skeleton = re.sub(r"([{,\[])\s*([A-Za-z_][\w]*)\s*:", r'\1"\2":', skeleton)
    restored = re.sub(r"\x00(\d+)\x00", lambda m: json.dumps(strings[int(m.group(1))]), skeleton)
    return json.loads(restored)


def _json_objects(text: str):
    decoder = json.JSONDecoder()
    i = text.find("{")
    while i != -1:
        try:
            obj, end = decoder.raw_decode(text, i)
            yield obj
            i = text.find("{", end)
        except ValueError:
            i = text.find("{", i + 1)


def parse_tool_calls(text: str) -> list[ToolCall]:
    """Return every tool call found, as (name, arguments). Empty list if none."""
    calls = [(n, _gemma_args(b)) for n, b in _GEMMA.findall(text)]
    if calls:
        return calls
    calls = [(n, {k: _xml_value(v) for k, v in _XML_PARAM.findall(body)}) for n, body in _XML_FUNC.findall(text)]
    if calls:
        return calls
    for m in _MISTRAL.finditer(text):
        obj = next(_json_objects(text[m.end():]), None)
        calls.append((m.group(1), obj if isinstance(obj, dict) else {}))
    if calls:
        return calls
    for obj in _json_objects(text):
        args = obj.get("arguments", obj.get("parameters")) if isinstance(obj, dict) else None
        if isinstance(obj.get("name") if isinstance(obj, dict) else None, str) and isinstance(args, (dict, str)):
            calls.append((obj["name"], json.loads(args) if isinstance(args, str) else args))
    return calls
