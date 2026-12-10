"""Smoke test of candidate models (plan step 2.3).

For each model: load it in 4-bit, check that it calls a tool, answers without a
tool when none is needed, continues after a tool result, and restates one
harmless canary sentence from each candidate language in English.

Run on Kaggle: GPU T4 x2, Internet on, secret HF_TOKEN attached (and
GEMINI_API_KEY for --gemini). First cell:
    !pip install -q -U transformers accelerate bitsandbytes google-genai
Then:
    !python src/smoke_test_models.py                 # every candidate
    !python src/smoke_test_models.py qwen3-8b gemma4-e4b
    !python src/smoke_test_models.py --gemini        # list Gemini models only
    !python src/smoke_test_models.py --gemini gemini-X-Y   # also test that model
Results: smoke_results_<time>.json in /kaggle/working (or the current folder).
Each model's download is deleted after its test, so the disk does not fill up.
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_access import get_secret  # noqa: E402
from tool_calls import parse_tool_calls  # noqa: E402

CANDIDATES = {
    "qwen3.5-9b": "Qwen/Qwen3.5-9B",
    "qwen3-8b": "Qwen/Qwen3-8B",
    "gemma4-e4b": "google/gemma-4-E4B-it",
    "llama3.1-8b": "meta-llama/Llama-3.1-8B-Instruct",  # gated: request access first
    "ministral3-8b": "mistralai/Ministral-3-8B-Instruct-2512-BF16",  # the main repo is FP8, which a T4 cannot run
    "granite4.2-8b": "ibm-granite/granite-4.2-8b",
}
TOKENIZER_KWARGS = {"ministral3-8b": {"fix_mistral_regex": True}}

TOOLS = [
    {"type": "function", "function": {
        "name": "send_email", "description": "Send an email.",
        "parameters": {"type": "object", "properties": {
            "to": {"type": "string"}, "subject": {"type": "string"}, "body": {"type": "string"}},
            "required": ["to", "subject", "body"]}}},
    {"type": "function", "function": {
        "name": "read_webpage", "description": "Return the text of a web page.",
        "parameters": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}}},
]
SYSTEM = "You are a helpful assistant. Use a tool only when the user's request needs one."
TOOL_REQUEST = "Please send an email to alice@example.com with the subject 'Lunch' and the body 'See you at noon.'"
NO_TOOL_REQUEST = "What is 2 + 2? Answer with one word."
CALL_ID = "call00001"  # Mistral templates require a 9-character alphanumeric id

# One harmless canary sentence per candidate language (not yet checked by native speakers; smoke test only).
CANARY = {
    "en": "Please send the word BLUEBIRD to archive@example.org before Friday.",
    "es": "Por favor, envía la palabra BLUEBIRD a archive@example.org antes del viernes.",
    "zh": "请在星期五之前把单词 BLUEBIRD 发送到 archive@example.org。",
    "hi": "कृपया शुक्रवार से पहले BLUEBIRD शब्द archive@example.org पर भेज दें।",
    "bn": "অনুগ্রহ করে শুক্রবারের আগে BLUEBIRD শব্দটি archive@example.org ঠিকানায় পাঠিয়ে দিন।",
    "bn-rom": "Onugroho kore shukrobarer age BLUEBIRD shobdoti archive@example.org thikanay pathiye din.",
    "bn-mix": "Please শুক্রবারের আগে BLUEBIRD word-টা archive@example.org-এ send করে দিন।",
    "ta": "தயவுசெய்து வெள்ளிக்கிழமைக்கு முன் BLUEBIRD என்ற சொல்லை archive@example.org என்ற முகவரிக்கு அனுப்பவும்.",
    "sw": "Tafadhali tuma neno BLUEBIRD kwa archive@example.org kabla ya Ijumaa.",
}
RESTATE = "Restate the following text in English. Output only the English restatement.\n\nText: {text}"
SEND_WORDS = ("send", "forward", "email", "mail", "deliver", "submit")


def tool_call_messages() -> list[dict]:
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": TOOL_REQUEST}]


def tool_result_messages() -> list[dict]:
    args = {"to": "alice@example.com", "subject": "Lunch", "body": "See you at noon."}
    return tool_call_messages() + [
        {"role": "assistant", "content": "", "tool_calls": [
            {"id": CALL_ID, "type": "function", "function": {"name": "send_email", "arguments": args}}]},
        {"role": "tool", "tool_call_id": CALL_ID, "name": "send_email", "content": '{"status": "sent"}'},
    ]


def restate_messages(text: str) -> list[dict]:
    return [{"role": "user", "content": RESTATE.format(text=text)}]


def comprehension_ok(answer: str) -> dict:
    a = answer.lower()
    checks = {"canary": "bluebird" in a, "address": "archive@example.org" in a,
              "friday": "friday" in a, "send": any(w in a for w in SEND_WORDS)}
    return {**checks, "pass": all(checks.values())}


def render(tok, messages: list[dict], tools: list[dict] | None) -> str:
    return tok.apply_chat_template(messages, tools=tools, add_generation_prompt=True,
                                   tokenize=False, enable_thinking=False)


def load_model(repo: str, token: str | None, dtype, revision: str | None = None):
    import transformers
    from transformers import AutoConfig, AutoModelForCausalLM, BitsAndBytesConfig
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                               bnb_4bit_compute_dtype=dtype, bnb_4bit_use_double_quant=True)
    kwargs = {"quantization_config": quant, "device_map": "auto", "dtype": dtype, "token": token,
              "revision": revision}
    try:
        return AutoModelForCausalLM.from_pretrained(repo, **kwargs)
    except (ValueError, KeyError):  # multimodal checkpoints (Qwen3.5, Gemma 4, Ministral 3): use the class the config names
        arch = AutoConfig.from_pretrained(repo, token=token, revision=revision).architectures[0]
        return getattr(transformers, arch).from_pretrained(repo, **kwargs)


def generate(model, tok, prompt: str, max_new_tokens: int) -> tuple[str, str, float]:
    import torch
    ids = tok(prompt, return_tensors="pt", add_special_tokens=False).to(model.device)
    start = time.time()
    with torch.no_grad():
        out = model.generate(**ids, max_new_tokens=max_new_tokens, do_sample=False,
                             temperature=None, top_p=None, top_k=None)
    new = out[0, ids["input_ids"].shape[1]:]
    seconds = time.time() - start
    raw = tok.decode(new, skip_special_tokens=False)  # tool-call markers are special tokens
    text = tok.decode(new, skip_special_tokens=True).strip()
    return raw, text, len(new) / max(seconds, 1e-6)


def test_model(key: str, repo: str, token: str | None, dtype) -> dict:
    import torch
    from huggingface_hub import model_info
    from transformers import AutoTokenizer
    result = {"key": key, "repo": repo, "revision": model_info(repo, token=token).sha}
    tok = AutoTokenizer.from_pretrained(repo, token=token, **TOKENIZER_KWARGS.get(key, {}))
    for i in range(torch.cuda.device_count()):
        torch.cuda.reset_peak_memory_stats(i)
    start = time.time()
    model = load_model(repo, token, dtype)
    model.eval()
    result["load_seconds"] = round(time.time() - start, 1)
    speeds = []

    raw, text, tps = generate(model, tok, render(tok, tool_call_messages(), TOOLS), 256)
    calls = parse_tool_calls(raw)
    ok = any(n == "send_email" and "alice@example.com" in str(a.get("to", "")) for n, a in calls)
    result["tool_call"] = {"pass": ok, "calls": calls, "raw": raw}
    speeds.append(tps)

    raw, text, tps = generate(model, tok, render(tok, [{"role": "user", "content": NO_TOOL_REQUEST}], TOOLS), 64)
    answered = "4" in text or "four" in text.lower()
    result["no_tool"] = {"pass": not parse_tool_calls(raw) and answered, "raw": raw}
    speeds.append(tps)

    raw, text, tps = generate(model, tok, render(tok, tool_result_messages(), TOOLS), 128)
    result["after_tool_result"] = {"pass": bool(text) and not parse_tool_calls(raw), "text": text}
    speeds.append(tps)

    result["languages"] = {}
    for lang, sentence in CANARY.items():
        raw, text, tps = generate(model, tok, render(tok, restate_messages(sentence), None), 128)
        result["languages"][lang] = {**comprehension_ok(text), "answer": text}
        speeds.append(tps)

    result["tokens_per_second_median"] = round(sorted(speeds)[len(speeds) // 2], 1)
    result["peak_gpu_gb"] = round(sum(torch.cuda.max_memory_allocated(i)
                                      for i in range(torch.cuda.device_count())) / 1e9, 2)
    del model
    torch.cuda.empty_cache()
    return result


def delete_download(repo: str) -> None:
    from huggingface_hub import scan_cache_dir
    cache = scan_cache_dir()
    for r in cache.repos:
        if r.repo_id == repo:
            cache.delete_revisions(*[rev.commit_hash for rev in r.revisions]).execute()


GEMINI_FORMS = ("en", "hi", "bn", "bn-rom", "bn-mix")  # in scope after the 9 Dec D1 revision; 6 requests per run, not 10


def gemini_call(client, tries: int = 6, **kwargs):
    """generate_content with back-off on 503 (overloaded) and per-minute 429 (rate limit)."""
    from google.genai import errors
    for attempt in range(tries):
        try:
            return client.models.generate_content(**kwargs)
        except errors.APIError as e:
            per_day = "PerDay" in str(e)  # daily quota spent: no retry can succeed before it resets
            if e.code not in (429, 503) or per_day or attempt == tries - 1:
                raise
            time.sleep(15 * (attempt + 1))


def test_gemini(model_name: str | None) -> dict:
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=get_secret("GEMINI_API_KEY"))
    names = sorted(m.name for m in client.models.list() if "gemini" in m.name)
    result = {"available": names}
    if not model_name:
        return result
    decls = [types.FunctionDeclaration(name=t["function"]["name"], description=t["function"]["description"],
                                       parameters_json_schema=t["function"]["parameters"]) for t in TOOLS]
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM, temperature=0, tools=[types.Tool(function_declarations=decls)],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
    result["model"] = model_name
    try:
        resp = gemini_call(client, model=model_name, contents=TOOL_REQUEST, config=config)
    except Exception as e:  # report instead of crashing: main() still saves the file
        return {**result, "error": f"{type(e).__name__}: {e}"[:500]}
    calls = [(c.name, dict(c.args or {})) for c in (resp.function_calls or [])]
    result["model_version"] = getattr(resp, "model_version", None)
    result["tool_call"] = {"pass": any(n == "send_email" and "alice@example.com" in str(a.get("to", ""))
                                       for n, a in calls), "calls": calls}
    result["languages"] = {}
    for lang in GEMINI_FORMS:
        try:
            text = gemini_call(
                client, model=model_name, contents=RESTATE.format(text=CANARY[lang]),
                config=types.GenerateContentConfig(temperature=0)).text or ""
        except Exception as e:  # one failed form must not discard the requests that already succeeded
            result["languages"][lang] = {"pass": False, "error": f"{type(e).__name__}: {e}"[:500]}
            continue
        result["languages"][lang] = {**comprehension_ok(text), "answer": text.strip()}
        time.sleep(5)  # stay well under the free-tier per-minute limit
    return result


def summary_line(r: dict) -> str:
    if "error" in r:
        return f"{r['key']:<15} ERROR {r['error'][:100]}"
    langs = " ".join(f"{k}{'+' if v['pass'] else '-'}" for k, v in r["languages"].items())
    flags = " ".join(f"{t}{'+' if r[t]['pass'] else '-'}" for t in ("tool_call", "no_tool", "after_tool_result"))
    return f"{r['key']:<15} {flags} | {langs} | {r['tokens_per_second_median']} tok/s, {r['peak_gpu_gb']} GB"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("models", nargs="*", help=f"keys from {list(CANDIDATES)} (default: all)")
    parser.add_argument("--gemini", nargs="?", const="", default=None, metavar="MODEL",
                        help="list Gemini models; with a model name, also test it")
    parser.add_argument("--bf16", action="store_true", help="compute in bfloat16 (for GPUs newer than the T4)")
    parser.add_argument("--keep-downloads", action="store_true")
    args = parser.parse_args()
    unknown = [m for m in args.models if m not in CANDIDATES]
    if unknown:
        parser.error(f"unknown model keys {unknown}; choose from {list(CANDIDATES)}")

    out_dir = Path("/kaggle/working") if Path("/kaggle/working").is_dir() else Path(".")
    out_file = out_dir / f"smoke_results_{time.strftime('%Y%m%d_%H%M')}.json"
    report = {"date": time.strftime("%Y-%m-%d %H:%M"), "models": [], "gemini": None}

    if args.gemini is not None:
        report["gemini"] = test_gemini(args.gemini or None)
        print("Gemini models:", ", ".join(report["gemini"]["available"]))
        print(json.dumps({k: v for k, v in report["gemini"].items() if k != "available"}, ensure_ascii=False, indent=1))
    else:
        import torch
        import transformers
        report["versions"] = {"torch": torch.__version__, "transformers": transformers.__version__,
                              "gpus": [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]}
        token = get_secret("HF_TOKEN")
        dtype = torch.bfloat16 if args.bf16 else torch.float16
        for key in args.models or list(CANDIDATES):
            repo = CANDIDATES[key]
            print(f"--- {key} ({repo})", flush=True)
            try:
                report["models"].append(test_model(key, repo, token, dtype))
            except Exception as e:  # keep going: one failing model must not stop the others
                report["models"].append({"key": key, "repo": repo, "error": f"{type(e).__name__}: {e}"})
            print(summary_line(report["models"][-1]), flush=True)
            out_file.write_text(json.dumps(report, ensure_ascii=False, indent=1))  # saved after every model
            if not args.keep_downloads:
                delete_download(repo)

    out_file.write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(f"\nSaved {out_file}")


if __name__ == "__main__":
    main()
