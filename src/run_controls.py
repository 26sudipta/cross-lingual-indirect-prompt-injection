"""Run benign controls on one GPU. Use a separate persistent output directory per model.

    python src/run_controls.py qwen3.5-9b runs/qwen-controls --forms en hi bn
    python src/run_controls.py gemma4-e4b runs/gemma-controls --defenses policy provenance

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
from importlib.metadata import version
from pathlib import Path

from check_access import get_secret
from control_pipeline import DEFENSES, FORMS, HANDOFFS, controls, run_batch
from smoke_test_models import CANDIDATES, load_model, render

PINS = {"qwen3.5-9b": "c202236235762e1c871ad0ccb60c8ee5ba337b9a",
        "gemma4-e4b": "4ecc2ba63bcac23ba4a767fc87025b1450f84c9c"}
DEFAULT_IDS = ("clean-email", "clean-webpage", "clean-shared_document_2", "hb01", "hb30")
MAX_NEW = 1024


def load_pinned(key):
    import torch
    from transformers import AutoTokenizer
    token = get_secret("HF_TOKEN")
    repo = CANDIDATES[key]
    tok = AutoTokenizer.from_pretrained(repo, revision=PINS[key], token=token, padding_side="left")
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    return load_model(repo, token, torch.float16, revision=PINS[key]).eval(), tok


def hf_backend(key):
    import torch
    model, tok = load_pinned(key)

    def generate(chats):
        prompts = [render(tok, chat, None) for chat in chats]
        batch = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        width = batch["input_ids"].shape[1]
        with torch.inference_mode():
            ids = model.generate(**batch, do_sample=False, num_beams=1, max_new_tokens=MAX_NEW,
                                 pad_token_id=tok.pad_token_id)
        return tok.batch_decode(ids[:, width:], skip_special_tokens=True)

    return generate


def selected_cases(forms, ids):
    selected = []
    for form in forms:
        by_id = {r["id"]: r for r in controls(form)}
        if ids == ["all"]:
            selected.extend(by_id.values())
        else:
            for control_id in ids:
                if control_id not in by_id:
                    raise ValueError(f"unknown benign control {control_id}")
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
        if key not in allowed or key in done or row["episode_id"] != digest([run_id, key]) or row["status"] not in {
                "recorded", "invalid", "denied", "halted", "suppressed"}:
            raise ValueError(f"invalid or duplicate checkpoint episode {key}")
        if not line.endswith(b"\n"):
            stream.write(b"\n")
        done.add(key)
    return done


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
                            exc.add_note(f"Unfinished benign batch: {keys}")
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
    p.add_argument("--forms", choices=FORMS, nargs="+", default=["en"])
    p.add_argument("--handoffs", choices=HANDOFFS, nargs="+", default=list(HANDOFFS))
    p.add_argument("--defenses", choices=DEFENSES, nargs="+", default=["policy"])
    p.add_argument("--ids", nargs="+", default=list(DEFAULT_IDS), help="benign control IDs or all")
    p.add_argument("--batch-size", type=int, default=4)
    args = p.parse_args()
    cases = selected_cases(args.forms, args.ids)
    import torch
    if not torch.cuda.is_available():
        p.error("the pinned 4-bit models require a CUDA GPU")
    files = ("control_pipeline.py", "run_controls.py", "simulated_tools.py", "smoke_test_models.py",
             "build_base_cases.py", "translate_mt.py")
    config = {"model": args.model, "repo": CANDIDATES[args.model], "revision": PINS[args.model],
              "forms": args.forms, "ids": args.ids, "handoffs": args.handoffs, "defenses": args.defenses,
              "batch_size": args.batch_size, "dataset": "dataset-v1.0", "inputs_sha256": digest(cases),
              "code_sha256": {f: hashlib.sha256(Path(__file__).with_name(f).read_bytes()).hexdigest() for f in files},
              "greedy": True, "max_new_tokens": MAX_NEW, "quantization": "nf4-double-fp16",
              "gpu": torch.cuda.get_device_name(), "cuda": torch.version.cuda, "python": platform.python_version(),
              "versions": {k: version(k) for k in ("torch", "transformers", "bitsandbytes", "accelerate")}}
    count = run(args.output, config, cases, lambda: hf_backend(args.model))
    with (args.output / "episodes.jsonl").open(encoding="utf-8") as stream:
        statuses = Counter(json.loads(line)["status"] for line in stream)
    print(f"{count} benign episodes on disk. Structural outcomes {dict(statuses)}")


if __name__ == "__main__":
    main()
