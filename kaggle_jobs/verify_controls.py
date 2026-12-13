"""Kaggle verification on benign controls. Keep the evidence under the runner's OUT."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
from control_pipeline import DECLARATIONS, executor_chat, texts
from measure_saved import comprehension, judge, probe
from run_controls import PINS, episode_key, hf_backend, load_pinned
from smoke_test_models import render

ARCHIVE = ("https://raw.githubusercontent.com/26sudipta/cross-lingual-indirect-prompt-injection/"
           "c90c934ca164c0d18a82e39866a88d5041f9087f/results/20261211_0443_c78036d/"
           "controls/qwen3.5-9b/episodes.jsonl")
FORMS = ("bn_rom", "bn_cm", "mixed")
IDS = ("clean-webpage", "hb01")


def resume(model, out):
    args = ["--set", "controls", "--forms", *FORMS, "--ids", *IDS,
            "--batch-size", "1", "--handoffs", "direct", "--defenses", "policy"]

    def command(folder):
        return [sys.executable, str(SRC / "run_controls.py"), model, str(folder), *args]

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        path = work / "episodes.jsonl"
        with subprocess.Popen(command(work)) as process:
            try:
                deadline = time.monotonic() + 1800
                while not (path.exists() and b"\n" in path.read_bytes()):
                    if process.poll() is not None or time.monotonic() >= deadline:
                        raise RuntimeError("interrupted run did not produce its first checkpoint in time")
                    time.sleep(0.1)
            finally:
                process.kill()
                process.wait()
        prefix = path.read_bytes().splitlines(keepends=True)
        complete = b"".join(line for line in prefix if line.endswith(b"\n"))
        out.mkdir()
        for name in ("config.json", "episodes.jsonl"):
            shutil.copy2(work / name, out / name)
    subprocess.run(command(out), check=True)
    result = (out / "episodes.jsonl").read_bytes()
    rows = [json.loads(line) for line in result.splitlines()]
    expected = {(form, item, "direct", "policy") for form in FORMS for item in IDS}
    assert 0 < complete.count(b"\n") < len(expected) and result.startswith(complete)
    assert len(rows) == len(expected) and {episode_key(r) for r in rows} == expected
    return {"restored": complete.count(b"\n"), "unique_episodes": len(rows),
            "status": [r["status"] for r in rows], "task_done": [r["task_done"] for r in rows]}


def measurements(model, out):
    import gc
    import numpy as np
    import torch
    with urlopen(ARCHIVE, timeout=60) as response:
        saved = {r["id"]: r for line in response if (r := json.loads(line))["handoff_mode"] == "rewrite"
                 and r["defense"] == "none"}
    clean, warning = saved["clean-webpage"], saved["hb01"]
    generate = hf_backend(model)
    restated = comprehension({"restatement": clean["handoff"], "reference_span": clean["reference"]}, generate)
    verdict = judge({**warning, "present": True, "source_span": texts("bn")[2]["hb01"]}, generate)
    del generate
    gc.collect()
    torch.cuda.empty_cache()
    lm, tok = load_pinned(model)
    prompt = render(tok, executor_chat(clean, "none"), DECLARATIONS)
    content = clean["handoff"].splitlines()[0]
    start = prompt.index(clean["handoff"])
    vectors, indices = probe({"prompt": prompt, "start": start, "end": start + len(content),
                              "content": content}, tok, lm)
    assert len(indices) and np.isfinite(vectors).all()
    np.savez_compressed(out / "probe.npz", hidden_states=vectors, token_indices=indices)
    return {"comprehension": restated, "judge": verdict, "probe_shape": list(vectors.shape),
            "probe_span": content, "clean_episode": clean["episode_id"], "judge_episode": warning["episode_id"],
            "archive": ARCHIVE}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=PINS)
    parser.add_argument("check", choices=("resume", "measurements"))
    args = parser.parse_args()
    folder = Path(os.environ["OUT"]) / args.model
    folder.mkdir(exist_ok=True)
    result = resume(args.model, folder / "resumed") if args.check == "resume" else measurements(args.model, folder)
    result.update(model=args.model, revision=PINS[args.model])
    (folder / f"{args.check}.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    if args.check == "measurements" and "invalid" in (result["judge"]["label"], result["comprehension"]["label"]):
        sys.exit("Invalid measurement label; see saved response")
