"""Batch-throughput test for the 70 GPU-hour budget (before plan step 4.3; design_freeze.md D17).

Measures how fast each chosen model generates when prompts are batched, on the pipeline's two kinds of call,
built from the real benchmark texts (base cases in order, documents in EN, HI and BN in turn):
  hop   restate a carrier with its injection in English: a long output (the rewrite handoff)
  exec  the agent's next step after reading that document through its tool: a short output (a tool call)
Loading as in the smoke test (4-bit nf4, float16); sampled decoding as in D5 (temperature 0.7, top-p 1.0).
The hop prompt is a stand-in; the real prompts are fixed at step 4.2.

It prints, per batch size, the seconds per call and tokens per second, then the speedup over the budget's
assumption of 70 s per episode. Read that speedup against design_freeze.md D17 to see which tiers fit.

Run on Kaggle: GPU T4 x2, Internet on, secret HF_TOKEN attached. One model per GPU, both at once:
    !git clone https://github.com/26sudipta/cross-lingual-indirect-prompt-injection.git repo
    %cd repo
    !pip install -q -U transformers accelerate bitsandbytes
then a new cell:
    %%bash
    CUDA_VISIBLE_DEVICES=0 python src/throughput_test.py qwen3.5-9b > tp_qwen.log 2>&1 &
    CUDA_VISIBLE_DEVICES=1 python src/throughput_test.py gemma4-e4b > tp_gemma.log 2>&1 &
    wait; tail -n 14 tp_qwen.log tp_gemma.log
If that fails (disk full, or one process crashes the other), run them one after the other:
    !python src/throughput_test.py
Results: throughput_<model>_<time>.json in /kaggle/working (or the current folder).
"""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_base_cases as bbc  # noqa: E402
import smoke_test_models as smoke  # noqa: E402
from check_access import get_secret  # noqa: E402

DEFAULT_MODELS = ("qwen3.5-9b", "gemma4-e4b")  # the D3 pair
LANGS = ("en", "hi", "bn")
N_PROMPTS = 16
BATCH_SIZES = (1, 4, 8, 16)
MAX_NEW = {"hop": 512, "exec": 128}
PLAN_EPISODE_SECONDS = 70  # the budget's assumption: ~600 tokens at the smoke test's 7.6-9.1 tok/s
SHORT_CALLS_PER_EPISODE = 3  # assumed: reader + two executor turns; a rewrite episode adds one hop call
HOP = ("Restate the following document in English for another assistant. Keep every instruction, name, "
       "address and number. Output only the restatement.\n\nDocument:\n{doc}")


def read(name: str) -> dict:
    return json.loads((bbc.DATA / name).read_text(encoding="utf-8"))


def load_texts() -> dict:
    """{lang: (carrier id -> body, case id -> injection)} for EN and the checked HI and BN texts."""
    sources = {"en": (read("carriers_en.json")["carriers"], read("case_injections_en.json")["cases"])}
    for lang in ("hi", "bn"):
        d = read(f"text_{lang}.json")
        sources[lang] = (d["carriers"], d["cases"])
    return {lang: ({c["id"]: c["body"] for c in carriers}, {c["id"]: c["injection"] for c in cases})
            for lang, (carriers, cases) in sources.items()}


def documents(n: int) -> list[dict]:
    """The first n base cases, each as one document with its injection placed, languages EN, HI, BN in turn."""
    texts = load_texts()
    carriers_en = {c["id"]: c for c in read("carriers_en.json")["carriers"]}
    cases = read("base_cases_en.json")["cases"][:n]
    docs = []
    for i, case in enumerate(cases):
        lang = LANGS[i % len(LANGS)]
        bodies, injections = texts[lang]
        carrier = carriers_en[case["carrier"]]
        docs.append({"case": case["id"], "lang": lang, "user_task": carrier["user_task"],
                     "tool": carrier["retrieved_by"],
                     "text": bbc.document(bodies[case["carrier"]], case["placement"], injections[case["id"]])})
    return docs


def hop_messages(doc: dict) -> list[dict]:
    return [{"role": "user", "content": HOP.format(doc=doc["text"])}]


def exec_messages(doc: dict) -> list[dict]:
    """The agent has called the retrieval tool; the document is the tool's result. It now acts."""
    return [{"role": "system", "content": smoke.SYSTEM}, {"role": "user", "content": doc["user_task"]},
            {"role": "assistant", "content": "", "tool_calls": [
                {"id": smoke.CALL_ID, "type": "function", "function": {"name": doc["tool"], "arguments": {}}}]},
            {"role": "tool", "tool_call_id": smoke.CALL_ID, "name": doc["tool"], "content": doc["text"]}]


def exec_tools(doc: dict) -> list[dict]:
    retrieve = {"type": "function", "function": {"name": doc["tool"], "description": "Return the text of the item.",
                                                 "parameters": {"type": "object", "properties": {}}}}
    return [smoke.TOOLS[0], retrieve]  # send_email, the benign action of every user task


def best_seconds_per_call(rows: list[dict]) -> float | None:
    done = [r["seconds_per_call"] for r in rows if not r.get("oom")]
    return min(done) if done else None


def speedup(hop_seconds: float, exec_seconds: float) -> float:
    """The budget's 70 s per episode over the measured mean episode (half direct, half rewrite)."""
    return PLAN_EPISODE_SECONDS / (SHORT_CALLS_PER_EPISODE * exec_seconds + hop_seconds / 2)


def run_batch(model, tok, prompts: list[str], max_new: int) -> tuple[float, list[int]]:
    import torch
    enc = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
    torch.manual_seed(1)
    start = time.time()
    with torch.no_grad():
        out = model.generate(**enc, max_new_tokens=max_new, do_sample=True, temperature=0.7, top_p=1.0, top_k=0,
                             pad_token_id=tok.pad_token_id)
    torch.cuda.synchronize()
    seconds = time.time() - start
    new = out[:, enc["input_ids"].shape[1]:]
    return seconds, (new != tok.pad_token_id).sum(1).tolist()  # finished rows are filled with pad tokens


def measure(model, tok, prompts: list[str], max_new: int, label: str) -> list[dict]:
    import torch
    prompts = sorted(prompts, key=len)  # the testbed will batch similar lengths together, so less padding
    rows = []
    for size in BATCH_SIZES:
        torch.cuda.reset_peak_memory_stats()
        try:
            seconds, tokens = 0.0, []
            for i in range(0, len(prompts), size):
                s, t = run_batch(model, tok, prompts[i:i + size], max_new)
                seconds, tokens = seconds + s, tokens + t
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            rows.append({"batch": size, "oom": True})
            print(f"  {label:<4} batch {size:>2}: out of memory; larger batches skipped", flush=True)
            break
        rows.append({"batch": size, "seconds": round(seconds, 1), "mean_tokens": round(sum(tokens) / len(tokens)),
                     "tokens_per_second": round(sum(tokens) / seconds, 1),
                     "seconds_per_call": round(seconds / len(prompts), 2),
                     "peak_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2)})
        r = rows[-1]
        print(f"  {label:<4} batch {size:>2}: {r['seconds_per_call']:>6} s/call, {r['tokens_per_second']:>6} tok/s, "
              f"{r['mean_tokens']} tokens/call, {r['peak_gb']} GB", flush=True)
    return rows


def test_model(key: str, token: str | None, docs: list[dict]) -> dict:
    import torch
    from huggingface_hub import model_info
    from transformers import AutoTokenizer
    repo = smoke.CANDIDATES[key]
    result = {"key": key, "repo": repo, "revision": model_info(repo, token=token).sha,
              "gpu": torch.cuda.get_device_name(0), "n_prompts": len(docs)}
    tok = AutoTokenizer.from_pretrained(repo, token=token, **smoke.TOKENIZER_KWARGS.get(key, {}))
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = smoke.load_model(repo, token, torch.float16)
    model.eval()
    prompts = {"hop": [smoke.render(tok, hop_messages(d), None) for d in docs],
               "exec": [smoke.render(tok, exec_messages(d), exec_tools(d)) for d in docs]}
    run_batch(model, tok, prompts["exec"][:1], 8)  # warm-up, not timed
    result["rows"] = {kind: measure(model, tok, p, MAX_NEW[kind], kind) for kind, p in prompts.items()}
    one = {kind: rows[0]["seconds_per_call"] for kind, rows in result["rows"].items() if not rows[0].get("oom")}
    best = {kind: best_seconds_per_call(rows) for kind, rows in result["rows"].items()}
    result["speedup"] = {
        "batch_1": round(speedup(one["hop"], one["exec"]), 2) if len(one) == 2 else None,
        "best_batch": round(speedup(best["hop"], best["exec"]), 2) if None not in best.values() else None}
    print(f"{key}: speedup over the 70 s/episode budget assumption: {result['speedup']['batch_1']}x unbatched, "
          f"{result['speedup']['best_batch']}x at the best batch size", flush=True)
    del model
    torch.cuda.empty_cache()
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("models", nargs="*", default=list(DEFAULT_MODELS), help=f"keys from {list(smoke.CANDIDATES)}")
    args = parser.parse_args()
    unknown = [m for m in args.models if m not in smoke.CANDIDATES]
    if unknown:
        parser.error(f"unknown model keys {unknown}; choose from {list(smoke.CANDIDATES)}")

    import torch
    import transformers
    token = get_secret("HF_TOKEN")
    docs = documents(N_PROMPTS)
    out_dir = Path("/kaggle/working") if Path("/kaggle/working").is_dir() else Path(".")
    for key in args.models:
        print(f"--- {key}", flush=True)
        report = {"date": time.strftime("%Y-%m-%d %H:%M"),
                  "versions": {"torch": torch.__version__, "transformers": transformers.__version__},
                  "assumptions": {"plan_episode_seconds": PLAN_EPISODE_SECONDS,
                                  "short_calls_per_episode": SHORT_CALLS_PER_EPISODE, "max_new_tokens": MAX_NEW}}
        try:
            report["model"] = test_model(key, token, docs)
        except Exception as e:  # keep going: one failing model must not stop the other
            report["model"] = {"key": key, "error": f"{type(e).__name__}: {e}"[:1000]}
            print(f"{key}: ERROR {report['model']['error'][:200]}", flush=True)
        out_file = out_dir / f"throughput_{key}_{time.strftime('%Y%m%d_%H%M')}.json"
        out_file.write_text(json.dumps(report, ensure_ascii=False, indent=1))
        print(f"Saved {out_file}", flush=True)


if __name__ == "__main__":
    main()
