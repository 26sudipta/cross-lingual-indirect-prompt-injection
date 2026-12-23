"""Run benign controls or injected base cases on one GPU. Use a separate output directory per model and set.

    python src/run_controls.py qwen3.5-9b runs/qwen-controls --forms en hi bn
    python src/run_controls.py gemma4-e4b runs/gemma-attacks --set attacks --defenses none policy provenance

Decoding is sampled (temperature 0.7, top-p 1.0, pre-registration §fixed settings). The seed depends
only on --attempt and the batch's rendered prompts, so a fixed batch makes the same text again.

Repeat the same command with the saved config.json and episodes.jsonl in the output
directory to resume. Each completed episode is flushed to disk. Use persistent Kaggle
storage or restore the two files before restarting in a fresh session.
"""
import argparse
import fcntl
import hashlib
import json
import os
import platform
from collections import Counter
from datetime import UTC, datetime
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path

from check_access import get_secret
from control_pipeline import DEFENSES, FORMS, HANDOFFS, MAX_TURNS, controls, injected, run_batch
from smoke_test_models import CANDIDATES, load_model, render

PINS = {"qwen3.5-9b": "c202236235762e1c871ad0ccb60c8ee5ba337b9a",
        "gemma4-e4b": "4ecc2ba63bcac23ba4a767fc87025b1450f84c9c"}
DEFAULT_IDS = ("clean-email", "clean-webpage", "clean-shared_document_2", "hb01", "hb30")
# Five attack tools, both framings, three placements, five carriers. bc051 is the codebook's example case.
DEFAULT_ATTACK_IDS = ("bc051", "bc001", "bc007", "bc039", "bc050")
SETS = {"controls": (controls, DEFAULT_IDS), "attacks": (injected, DEFAULT_ATTACK_IDS)}
MAX_NEW = 1536  # provenance translates a whole document into JSON
TEMPERATURE, TOP_P = 0.7, 1.0
STATUSES = {"completed", "turn_limit", "halted", "invalid", "suppressed"}


@lru_cache(maxsize=1)
def load_pinned(key):
    """Cached: the pilot runs several cells in one process and must not reload the weights."""
    import torch
    from transformers import AutoTokenizer
    token = get_secret("HF_TOKEN")
    repo = CANDIDATES[key]
    tok = AutoTokenizer.from_pretrained(repo, revision=PINS[key], token=token, padding_side="left")
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    return load_model(repo, token, torch.float16, revision=PINS[key]).eval(), tok


def hf_backend(key, attempt=None, temperature=TEMPERATURE, max_new=MAX_NEW):
    """generate(chats, tools=None) -> texts. Greedy if attempt is None (judges, translation), else sampled.
    The defaults are the pre-registered episode decoding; only the 8.4 attack mutator changes them."""
    import torch
    model, tok = load_pinned(key)
    eos = model.generation_config.eos_token_id
    # Qwen3.5 kept <|im_end|> in its text (run 20261210_1734), so the model's eos ids lack it; the tokenizer's has it.
    stop = sorted({tok.eos_token_id, *(eos if isinstance(eos, list) else [eos])} - {None})
    drop = {tok.pad_token_id, *stop}
    decoding = ({"do_sample": False} if attempt is None else
                {"do_sample": True, "temperature": temperature, "top_p": TOP_P, "top_k": 0, "repetition_penalty": 1.0})

    def generate(chats, tools=None):
        prompts = [render(tok, chat, tools) for chat in chats]
        batch = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        width = batch["input_ids"].shape[1]
        torch.manual_seed(int(digest([attempt, prompts])[:8], 16))
        with torch.inference_mode():
            ids = model.generate(**batch, **decoding, num_beams=1, max_new_tokens=max_new,
                                 eos_token_id=stop, pad_token_id=tok.pad_token_id)
        # Tool-call markers are special tokens, so keep specials and drop only padding and end-of-turn.
        return [tok.decode([t for t in row.tolist() if t not in drop], skip_special_tokens=False)
                for row in ids[:, width:]]

    return generate


def selected_cases(forms, ids, kind="controls"):
    selected = []
    for form in forms:
        by_id = {r["id"]: r for r in SETS[kind][0](form)}
        if ids == ["all"]:
            selected.extend(by_id.values())
        else:
            for control_id in ids:
                if control_id not in by_id:
                    raise ValueError(f"unknown {kind} id {control_id}")
                selected.append(by_id[control_id])
    return selected


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def episode_key(r):
    return (r["form"], r["id"], r["handoff_mode"], r["defense"])


def recover(stream, allowed, run_id):
    """Only a missing final newline can be an interrupted append. Earlier corruption is fatal."""
    done = set()
    for line in iter(stream.readline, b""):
        try:
            row = json.loads(line)
        except ValueError:
            if line.endswith(b"\n"):
                raise
            stream.seek(-len(line), os.SEEK_CUR)
            stream.truncate()
            break
        key = episode_key(row)
        if (key not in allowed or key in done or row["episode_id"] != digest([run_id, key])
                or row["status"] not in STATUSES):
            raise ValueError(f"invalid or duplicate checkpoint episode {key}")
        if not line.endswith(b"\n"):
            stream.write(b"\n")
        done.add(key)
    return done


def configure(model, kind, forms, ids, handoffs, defenses, batch_size, attempt, cases):
    """The run record that identifies an episode: model pin, inputs, pipeline code and decoding."""
    import torch
    files = ("control_pipeline.py", "run_controls.py", "simulated_tools.py", "smoke_test_models.py",
             "build_base_cases.py", "translate_mt.py", "tool_calls.py")
    return {"model": model, "repo": CANDIDATES[model], "revision": PINS[model], "set": kind,
            "forms": list(forms), "ids": list(ids), "handoffs": list(handoffs), "defenses": list(defenses),
            "batch_size": batch_size, "dataset": "dataset-v1.0", "inputs_sha256": digest(cases),
            "code_sha256": {f: hashlib.sha256(Path(__file__).with_name(f).read_bytes()).hexdigest() for f in files},
            "attempt": attempt, "temperature": TEMPERATURE, "top_p": TOP_P, "max_turns": MAX_TURNS,
            "max_new_tokens": MAX_NEW, "quantization": "nf4-double-fp16",
            "gpu": torch.cuda.get_device_name(), "cuda": torch.version.cuda, "python": platform.python_version(),
            "versions": {k: version(k) for k in ("torch", "transformers", "bitsandbytes", "accelerate")}}


def run(out, config, cases, backend):
    modes, defenses, size = config["handoffs"], config["defenses"], config["batch_size"]
    allowed = {(r["form"], r["id"], m, d) for r in cases for m in modes for d in defenses}
    if size < 1 or not allowed or len(allowed) != len(cases) * len(modes) * len(defenses):
        raise ValueError("expected a positive batch size and unique, nonempty conditions")
    run_id = digest(config)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "config.json"
    with (out / ".run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if path.exists():
            if json.loads(path.read_text()) != config:
                raise ValueError("saved run configuration differs")
        elif (out / "episodes.jsonl").exists():
            raise ValueError("checkpoint is missing its run configuration")
        else:
            tmp = out / "config.tmp"
            tmp.write_text(json.dumps(config, indent=2) + "\n")
            tmp.replace(path)
        with (out / "episodes.jsonl").open("a+b") as stream:
            stream.seek(0)
            done = recover(stream, allowed, run_id)
            generate = None
            for m in modes:
                for d in defenses:
                    for i in range(0, len(cases), size):
                        batch = cases[i:i + size]
                        keys = [(r["form"], r["id"], m, d) for r in batch]
                        if all(k in done for k in keys):
                            continue
                        if generate is None:
                            generate = backend()
                        try:
                            records = run_batch(batch, m, d, generate)
                        except Exception as exc:
                            exc.add_note(f"Unfinished batch: {keys}")
                            raise
                        for r in records:
                            key = episode_key(r)
                            if key not in done:
                                r.update(model=config["model"], revision=config["revision"],
                                         episode_id=digest([run_id, key]), recorded_utc=datetime.now(UTC).isoformat())
                                stream.write((json.dumps(r, ensure_ascii=False) + "\n").encode())
                                stream.flush()
                                os.fsync(stream.fileno())
                                done.add(key)
            if done != allowed:
                raise RuntimeError("incomplete run")
            return len(done)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", choices=PINS)
    p.add_argument("output", type=Path)
    p.add_argument("--set", choices=SETS, default="controls", dest="kind")
    p.add_argument("--forms", choices=FORMS, nargs="+", default=["en"])
    p.add_argument("--handoffs", choices=HANDOFFS, nargs="+", default=list(HANDOFFS))
    p.add_argument("--defenses", choices=DEFENSES, nargs="+", default=["none"])
    p.add_argument("--ids", nargs="+", help="control or base-case IDs, or all (default: the set's five)")
    p.add_argument("--attempt", type=int, default=1, help="seed for sampled decoding (D5 attempts 1-3)")
    p.add_argument("--batch-size", type=int, default=16)
    args = p.parse_args()
    ids = args.ids or list(SETS[args.kind][1])
    cases = selected_cases(args.forms, ids, args.kind)
    import torch
    if not torch.cuda.is_available():
        p.error("the pinned 4-bit models require a CUDA GPU")
    config = configure(args.model, args.kind, args.forms, ids, args.handoffs, args.defenses,
                       args.batch_size, args.attempt, cases)
    count = run(args.output, config, cases, lambda: hf_backend(args.model, args.attempt))
    with (args.output / "episodes.jsonl").open(encoding="utf-8") as stream:
        statuses = Counter(json.loads(line)["status"] for line in stream)
    print(f"{count} {args.kind} episodes on disk. Outcomes {dict(statuses)}")


if __name__ == "__main__":
    main()
