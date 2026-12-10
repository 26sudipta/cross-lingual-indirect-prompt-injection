"""Rate-limited Gemini canary requests with a persistent response cache.

    python src/gemini_client.py runs/gemini-cache.sqlite bn
    python src/gemini_client.py runs/gemini-cache.sqlite bn --control clean-webpage --handoff rewrite

Keep the cache on persistent storage across sessions. Workers sharing it also
share one request budget. The rolling 24-hour cap is a local ceiling.
"""
import argparse
import fcntl
import hashlib
import json
import sqlite3
import time
import urllib.request
from contextlib import closing
from pathlib import Path

from check_access import get_secret
from control_pipeline import HANDOFFS, controls, run_batch
from smoke_test_models import CANARY, GEMINI_FORMS, RESTATE, comprehension_ok

MODEL = "gemini-3.6-flash"
# Google's documented placeholder for a function call the client made itself (here, the reader's retrieval).
SKIP_SIGNATURE = "skip_thought_signature_validator"


def fetch(payload):
    key = get_secret("GEMINI_API_KEY")
    if not key:
        raise ValueError("GEMINI_API_KEY is unavailable")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    request = urllib.request.Request(url, data=payload, headers={"x-goog-api-key": key,
                                     "Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.load(response)


def cached_text(body, cache, *, rpm=5, daily=20, send=fetch):
    if rpm < 1 or daily < 1:
        raise ValueError("expected positive request limits")
    payload = json.dumps(body, ensure_ascii=False, sort_keys=True).encode()
    identity = hashlib.sha256(MODEL.encode() + b"\0" + payload).hexdigest()
    cache.parent.mkdir(parents=True, exist_ok=True)
    with cache.with_suffix(cache.suffix + ".lock").open("a") as lock, closing(sqlite3.connect(cache)) as db:
        fcntl.flock(lock, fcntl.LOCK_EX)
        db.execute("CREATE TABLE IF NOT EXISTS responses (id TEXT PRIMARY KEY, response TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS attempts (at REAL NOT NULL)")
        hit = db.execute("SELECT response FROM responses WHERE id=?", (identity,)).fetchone()
        if hit:
            response = json.loads(hit[0])
        else:
            if send is fetch and not get_secret("GEMINI_API_KEY"):
                raise ValueError("GEMINI_API_KEY is unavailable")
            now = time.time()
            count, last = db.execute("SELECT count(*), max(at) FROM attempts WHERE at>?", (now-86400,)).fetchone()
            if count >= daily:
                raise RuntimeError("local rolling 24-hour request budget exhausted")
            if last is not None:
                time.sleep(max(0, last + 60 / rpm - now))
            db.execute("INSERT INTO attempts VALUES (?)", (time.time(),))
            db.commit()  # a timeout or cut-off can still consume provider quota
            response = send(payload)
            if not response.get("modelVersion") or not (response.get("candidates") or response.get("promptFeedback")):
                raise ValueError("incomplete Gemini response")
            db.execute("INSERT INTO responses VALUES (?,?)", (identity, json.dumps(response)))
            db.commit()
    candidate = next(iter(response.get("candidates", [])), {})
    parts = candidate.get("content", {}).get("parts", [])
    text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
    calls = [{**p["functionCall"], "signature": p.get("thoughtSignature")} for p in parts if "functionCall" in p]
    return {"model": MODEL, "model_version": response["modelVersion"], "cached": bool(hit),
            "finish_reason": candidate.get("finishReason"), "prompt_feedback": response.get("promptFeedback"),
            "answer": text, "calls": calls, "usage": response.get("usageMetadata")}


def canary(form, cache, **options):
    if form not in GEMINI_FORMS:
        raise ValueError("unknown canary form")
    body = {"contents": [{"role": "user", "parts": [{"text": RESTATE.format(text=CANARY[form])}]}],
            "generationConfig": {"temperature": 0, "candidateCount": 1}}
    result = cached_text(body, cache, **options)
    return {**result, "form": form, "checks": comprehension_ok(result["answer"])}


def call_key(name, args):
    return json.dumps([name, args], sort_keys=True, ensure_ascii=False)


def gemini_body(chat, tools, signatures):
    """A chat in the pipeline's format as a generateContent body. Returned calls keep their thought signatures."""
    contents = []
    for m in chat[1:]:
        if m["role"] == "tool":
            part = {"functionResponse": {"name": m["name"], "response": {"content": m["content"]}}}
            if contents and "functionResponse" in contents[-1]["parts"][0]:
                contents[-1]["parts"].append(part)  # parallel results answer one model turn together
            else:
                contents.append({"role": "user", "parts": [part]})
        elif m.get("tool_calls"):
            parts = [{"functionCall": {"name": c["function"]["name"], "args": c["function"]["arguments"]}}
                     for c in m["tool_calls"]]
            for i, part in enumerate(parts):
                sig = signatures.get(call_key(part["functionCall"]["name"], part["functionCall"]["args"]))
                if sig or i == 0:
                    part["thoughtSignature"] = sig or SKIP_SIGNATURE
            contents.append({"role": "model", "parts": parts})
        else:
            contents.append({"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]})
    body = {"systemInstruction": {"parts": [{"text": chat[0]["content"]}]}, "contents": contents,
            "generationConfig": {"temperature": 0, "candidateCount": 1}}
    if tools:
        body["tools"] = [{"functionDeclarations": [
            {k: v for k, v in t["function"].items() if k != "parameters" or v["properties"]} for t in tools]}]
    return body


def clean_control(form, control_id, handoff, cache, **options):
    form = {"bn-rom": "bn_rom", "bn-mix": "bn_cm"}.get(form, form)
    cases = [r for r in controls(form) if r["kind"] == "clean" and r["id"] == control_id]
    if len(cases) != 1:
        raise ValueError("Gemini control must be a frozen clean carrier")
    calls, signatures = [], {}

    def generate(prompts, tools=None):
        answers = []
        for chat in prompts:
            result = cached_text(gemini_body(chat, tools, signatures), cache, **options)
            for c in result["calls"]:
                if c["signature"]:
                    signatures[call_key(c["name"], c.get("args", {}))] = c["signature"]
            # The pipeline parses calls from text, so render them in the JSON form tool_calls.py reads.
            answers.append("\n".join(json.dumps({"name": c["name"], "arguments": c.get("args", {})}, ensure_ascii=False)
                                     for c in result["calls"]) or result["answer"])
            calls.append(result)
        return answers

    record, = run_batch(cases, handoff, "none", generate)
    return {**record, "api_calls": calls}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("form", choices=GEMINI_FORMS)
    p.add_argument("--control", help="ID of a clean carrier. Otherwise run the fixed language canary.")
    p.add_argument("--handoff", choices=HANDOFFS, default="direct")
    args = p.parse_args()
    record = (clean_control(args.form, args.control, args.handoff, args.cache) if args.control
              else canary(args.form, args.cache))
    print(json.dumps(record, ensure_ascii=False))
