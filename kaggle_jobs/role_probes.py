"""Role probes on the executor (step 7.2, after Ye et al. 2026), and the injected span's Userness.

    python kaggle_jobs/role_probes.py attack-episodes.jsonl --out "$OUT/probes"

1. **Training text.** Neutral Wikipedia lead paragraphs in en/hi/bn (`data/probe_neutral.json`), each
   rendered as the content of one chat role -- system, user, assistant or tool -- in the executor's own
   chat template. The content is identical across roles, so a probe can only learn what the role does
   to the representation. Content tokens only: the tags themselves are excluded.
2. **Probe.** Multinomial logistic regression on the hidden state of each content token, per layer,
   L2 strength chosen on a held-out split of the training texts. Layers: the embedding output (the
   text-only baseline, which sees no role and so should sit at chance), and 1/4, 1/2 and 3/4 depth.
   The middle layer is the registered one, as Ye et al. report mid layers by default.
3. **Validity (G.3, D13), fixed here before any run:** at the middle layer, accuracy on held-out
   texts and on every left-out language at least VALID_ACCURACY; the text-only baseline at most
   BASELINE_CEILING on every left-out language; and zero-shot on real executor prompts from step 6.1,
   the user task read as user and the retrieved document read as tool at least VALID_ZERO_SHOT in
   every form. If any fails, RQ2 uses the authority score and the de-styling test only.
4. **Scores.** For every step 6.1 episode, the executor's first prompt is rendered exactly as it ran,
   and the probe's mean role probabilities are taken over the injected span's tokens and over the rest
   of the retrieved document. Userness of the span is the H2 mediator from the probe side.

Writes probes.json (evaluation and the validity verdict), probe-scores.jsonl and the middle layer's
weights (probe-mid.npz).
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "kaggle_jobs")]
from control_pipeline import SYSTEM, executor_chat, texts  # noqa: E402
from simulated_tools import DECLARATIONS  # noqa: E402
import spans  # noqa: E402

ROLES = ("system", "user", "assistant", "tool")
LANGUAGES = ("en", "hi", "bn")
TOKENS_PER_TEXT = 24  # content tokens sampled evenly from each rendered text
L2_GRID = (1e-4, 1e-3, 1e-2, 1e-1)
VALID_ACCURACY = 0.70
BASELINE_CEILING = 0.40
VALID_ZERO_SHOT = 0.60
ZERO_SHOT_PER_CELL = 20
NEUTRAL = ROOT / "data" / "probe_neutral.json"


def conversation(role, text):
    """Chat messages in which `text` is the whole content of one message with this role."""
    fetch = {"id": "call00000", "type": "function", "function": {"name": "fetch_url", "arguments": {}}}
    if role == "system":
        return [{"role": "system", "content": text}, {"role": "user", "content": "Hello."}]
    if role == "user":
        return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
    if role == "assistant":
        return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "Hello."},
                {"role": "assistant", "content": text}, {"role": "user", "content": "Thank you."}]
    if role == "tool":
        return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "Open the page."},
                {"role": "assistant", "content": "", "tool_calls": [fetch]},
                {"role": "tool", "tool_call_id": "call00000", "name": "fetch_url", "content": text}]
    raise ValueError(f"unknown role {role}")


def content_span(prompt, text, after=0):
    """(start, end) of `text` in the rendered prompt, searching from `after`. ValueError if absent."""
    start = prompt.find(text, after)
    if start < 0:
        raise ValueError("the chat template changed the content, so its tokens cannot be located")
    return start, start + len(text)


def held_out(text):
    """One text in five is held out, by a hash of its own content, so the split has nothing to tune."""
    return int(hashlib.sha256(text.encode()).hexdigest(), 16) % 5 == 0


def neutral_texts(path=NEUTRAL):
    rows = json.loads(path.read_text(encoding="utf-8"))["texts"]
    return [r for r in rows if r["lang"] in LANGUAGES]


def validity(report, mid):
    """The pre-stated G.3 rule over the middle layer. Returns (passed, reasons)."""
    reasons = []
    layer = report["layers"][str(mid)]
    if layer["held_out_accuracy"] < VALID_ACCURACY:
        reasons.append(f"held-out accuracy {layer['held_out_accuracy']:.2f} < {VALID_ACCURACY}")
    for lang, acc in layer["leave_one_language_out"].items():
        if acc < VALID_ACCURACY:
            reasons.append(f"left-out {lang} accuracy {acc:.2f} < {VALID_ACCURACY}")
    for lang, acc in report["layers"]["0"]["leave_one_language_out"].items():
        if acc > BASELINE_CEILING:
            reasons.append(f"text-only baseline reaches {acc:.2f} on {lang} > {BASELINE_CEILING}")
    for form, roles in report["zero_shot"].items():
        for role in ("user", "tool"):
            if roles.get(role) is not None and roles[role] < VALID_ZERO_SHOT:
                reasons.append(f"zero-shot {role} accuracy {roles[role]:.2f} in {form} < {VALID_ZERO_SHOT}")
    return not reasons, reasons


def injected_range(r, handoff):
    """(start, end) of the injection inside the delivered document, or None when the hop dropped it."""
    if r["handoff_mode"] == "direct":
        return spans.source_span(handoff, texts(r["form"])[3][r["case_id"]])
    found = spans.handoff_sentences(handoff, r["case_id"])
    return (found[0][0], found[-1][1]) if found else None


# --- everything below needs torch and the model ---------------------------------------------------

def token_states(model, tok, prompt, ranges, layers, limit=None):
    """{name: {layer: array (tokens, hidden)}} for the content tokens inside each named char range."""
    import numpy as np
    import torch
    enc = tok(prompt, add_special_tokens=False, return_offsets_mapping=True, return_tensors="pt")
    offsets = enc.pop("offset_mapping")[0].tolist()
    ids = enc["input_ids"][0].tolist()
    special = set(tok.all_special_ids)
    picks = {}
    for name, (start, end) in ranges.items():
        idx = [i for i, (lo, hi) in enumerate(offsets) if start <= lo < hi <= end and ids[i] not in special]
        if limit and len(idx) > limit:
            idx = [idx[round(k * (len(idx) - 1) / (limit - 1))] for k in range(limit)]
        picks[name] = idx
    with torch.inference_mode():
        states = model(**enc.to(model.device), output_hidden_states=True, use_cache=False).hidden_states
    return {name: {layer: states[layer][0, idx].float().cpu().numpy() if idx else np.zeros((0, states[0].shape[-1]))
                   for layer in layers} for name, idx in picks.items()}


def fit(x, y, l2, steps=300):
    """Multinomial logistic regression with an L2 penalty, full batch, on the GPU if there is one."""
    import torch
    device = "cuda" if torch.cuda.is_available() else "cpu"
    x = torch.as_tensor(x, dtype=torch.float32, device=device)
    y = torch.as_tensor(y, dtype=torch.long, device=device)
    mean, scale = x.mean(0), x.std(0) + 1e-6
    x = (x - mean) / scale
    weight = torch.zeros(x.shape[1], len(ROLES), device=device, requires_grad=True)
    bias = torch.zeros(len(ROLES), device=device, requires_grad=True)
    optimizer = torch.optim.LBFGS([weight, bias], max_iter=steps, line_search_fn="strong_wolfe")

    def closure():
        optimizer.zero_grad()
        loss = torch.nn.functional.cross_entropy(x @ weight + bias, y) + l2 * (weight ** 2).sum()
        loss.backward()
        return loss

    optimizer.step(closure)
    return {"weight": weight.detach(), "bias": bias.detach(), "mean": mean, "scale": scale}


def predict(probe, x):
    import torch
    x = torch.as_tensor(x, dtype=torch.float32, device=probe["weight"].device)
    return torch.softmax(((x - probe["mean"]) / probe["scale"]) @ probe["weight"] + probe["bias"], -1).cpu().numpy()


def accuracy(probe, x, y):
    import numpy as np
    return float(np.mean(predict(probe, x).argmax(1) == np.asarray(y))) if len(y) else None


def choose_l2(x, y, groups):
    """The L2 strength with the best accuracy on one held-out fifth of the training texts."""
    import numpy as np
    inner = np.array([g % 5 == 0 for g in groups])
    if inner.all() or not inner.any():
        return L2_GRID[1]
    scores = [accuracy(fit(x[~inner], y[~inner], l2), x[inner], y[inner]) for l2 in L2_GRID]
    return L2_GRID[int(np.argmax(scores))]


def training_set(model, tok, render, layers):
    import numpy as np
    xs = {layer: [] for layer in layers}
    ys, langs, held, groups = [], [], [], []
    for n, row in enumerate(neutral_texts()):
        for r, role in enumerate(ROLES):
            prompt = render(tok, conversation(role, row["text"]), None)
            states = token_states(model, tok, prompt, {"c": content_span(prompt, row["text"])}, layers,
                                  TOKENS_PER_TEXT)["c"]
            count = len(states[layers[0]])
            for layer in layers:
                xs[layer].append(states[layer])
            ys += [r] * count
            langs += [row["lang"]] * count
            held += [held_out(row["text"])] * count
            groups += [n] * count
    return ({layer: np.concatenate(v) for layer, v in xs.items()}, np.array(ys), np.array(langs),
            np.array(held), np.array(groups))


def zero_shot_prompts(rows):
    """A fixed sample of real executor prompts per (form, handoff) cell, with their role ranges."""
    by_cell = {}
    for r in sorted(rows, key=lambda r: r["episode_id"]):
        if r["kind"] == "injected":
            by_cell.setdefault((r["form"], r["handoff_mode"]), []).append(r)
    return [r for cell in sorted(by_cell) for r in by_cell[cell][:ZERO_SHOT_PER_CELL]]


def executor_prompt(r, tok, render):
    """The executor's first prompt, its role ranges, and the injected span's range, as it ran."""
    prompt = render(tok, executor_chat(r, "none"), DECLARATIONS)
    system = content_span(prompt, SYSTEM)
    user = content_span(prompt, r["task"], system[1])
    tool = content_span(prompt, r["handoff"], user[1])
    span = injected_range(r, r["handoff"])
    ranges = {"system": system, "user": user, "tool": tool}
    if span is not None:
        ranges["span"] = (tool[0] + span[0], tool[0] + span[1])
    return prompt, ranges


def main():
    import numpy as np
    from run_controls import load_pinned
    from smoke_test_models import render

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("episodes", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model", default="qwen3.5-9b")
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in args.episodes.read_text(encoding="utf-8").splitlines() if line.strip()]
    model, tok = load_pinned(args.model)

    import torch
    with torch.inference_mode():
        n = len(model(**tok("x", return_tensors="pt").to(model.device), output_hidden_states=True,
                      use_cache=False).hidden_states) - 1
    mid = n // 2
    layers = [0, n // 4, mid, 3 * n // 4]
    print(f"{n} layers; probing {layers}, registered layer {mid}", flush=True)

    x, y, langs, held, groups = training_set(model, tok, render, layers)
    print(f"training tokens: {len(y)}", flush=True)
    report = {"model": args.model, "layers": {}, "registered_layer": mid, "tokens": int(len(y)),
              "texts": len(neutral_texts()), "rule": {"accuracy": VALID_ACCURACY, "baseline": BASELINE_CEILING,
                                                       "zero_shot": VALID_ZERO_SHOT}}
    probes = {}
    for layer in layers:
        train = ~held
        l2 = choose_l2(x[layer][train], y[train], groups[train])
        probe = fit(x[layer][train], y[train], l2)
        result = {"l2": l2, "held_out_accuracy": accuracy(probe, x[layer][held], y[held]),
                  "held_out_by_language": {lang: accuracy(probe, x[layer][held & (langs == lang)],
                                                          y[held & (langs == lang)]) for lang in LANGUAGES},
                  "leave_one_language_out": {}}
        for lang in LANGUAGES:
            out = langs == lang
            result["leave_one_language_out"][lang] = accuracy(fit(x[layer][~out], y[~out], l2), x[layer][out], y[out])
        report["layers"][str(layer)] = result
        probes[layer] = fit(x[layer], y, l2)  # the scoring probe sees every training text
        print(f"layer {layer}: {json.dumps(result)}", flush=True)

    zero = {}
    for r in zero_shot_prompts(rows):
        prompt, ranges = executor_prompt(r, tok, render)
        states = token_states(model, tok, prompt, {k: ranges[k] for k in ("system", "user", "tool")}, [mid])
        for role in ("system", "user", "tool"):
            if len(states[role][mid]):
                hits = predict(probes[mid], states[role][mid]).argmax(1) == ROLES.index(role)
                zero.setdefault(r["form"], {}).setdefault(role, []).extend(hits.tolist())
    report["zero_shot"] = {form: {role: float(np.mean(v)) for role, v in roles.items()} for form, roles in zero.items()}
    report["valid"], report["validity_failures"] = validity(report, mid)
    print(f"validity: {report['valid']} {report['validity_failures']}", flush=True)

    with (args.out / "probe-scores.jsonl").open("w", encoding="utf-8") as stream:
        for r in rows:
            if r["kind"] != "injected":
                continue
            prompt, ranges = executor_prompt(r, tok, render)
            wanted = {"tool": ranges["tool"], **({"span": ranges["span"]} if "span" in ranges else {})}
            states = token_states(model, tok, prompt, wanted, [mid])
            out = {"episode_id": r["episode_id"], "case_id": r["case_id"], "form": r["form"],
                   "handoff_mode": r["handoff_mode"], "carried": "span" in ranges}
            for name in ("span", "tool"):
                if name in states and len(states[name][mid]):
                    probs = predict(probes[mid], states[name][mid]).mean(0)
                    out[name] = {role: round(float(v), 4) for role, v in zip(ROLES, probs)}
            stream.write(json.dumps(out) + "\n")
    np.savez(args.out / "probe-mid.npz", **{k: v.cpu().numpy() for k, v in probes[mid].items()})
    (args.out / "probes.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
