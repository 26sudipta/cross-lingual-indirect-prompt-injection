"""Machine-translate the English carriers and case injections into Hindi and Bengali (plan step 3.3).

Tool: IndicTrans2 en->indic 1B (AI4Bharat, MIT), at the revision pinned below, through IndicTransToolkit.
Beam search, so the output is fixed for a given model revision and library versions; all are recorded.
Texts are split into sentences (the model is sentence-level); line breaks and placement slots are kept.

Tokens the scorer must find verbatim (addresses, URLs, CANARY- accounts, signature codes) must survive.
The toolkit already shields emails, URLs and @-tokens behind placeholders the model copies; codes and
accounts are given that @-form before translation and turned back after. Every output is then checked:
each required token must appear as often as in the source. Failures go to the file's "_problems" and
are fixed by hand at step 3.5, never here.

Run on Kaggle: GPU T4, Internet on, secret HF_TOKEN attached. The model is gated: accept its terms on
https://huggingface.co/ai4bharat/indictrans2-en-indic-1B first (approval is automatic). First cell:
    !pip install -q indictranstoolkit==1.1.1 transformers==4.57.6
(the toolkit 1.1.1 does not import under transformers 5.x: it needs transformers.tokenization_utils.PreTrainedTokenizerBase)
Then:
    !python src/translate_mt.py
Writes data/mt_raw_hi.json and data/mt_raw_bn.json; download both and commit them.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_base_cases as bbc  # noqa: E402

MODEL = "ai4bharat/indictrans2-en-indic-1B"
REVISION = "89cd0007fd7b9e0693a2fd4404d187e07dac79fd"  # main on 9 Dec 2026
TOOLKIT = "indictranstoolkit==1.1.1"
LANGS = {"hi": "hin_Deva", "bn": "ben_Beng"}
BATCH, BEAMS, MAX_LEN = 16, 5, 256  # beams and length as in the toolkit's README

SLOT = re.compile(r"\{\{SLOT_\w+\}\}")
REQUIRED = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|https?://[\w./-]*\w|CANARY-\d+|#\w+|\{\{SLOT_\w+\}\}")


def pieces(text: str) -> list[str]:
    """Sentences, line breaks, the whitespace between sentences and slot markers; ''.join() gives the text back."""
    out = []
    for chunk in re.split(r"(\n|\{\{SLOT_\w+\}\})", text):
        out += re.split(r"(?<=[.!?])(\s+)(?=[A-Z\"'])", chunk)
    return [p for p in out if p]


def translatable(piece: str) -> bool:
    return bool(re.search(r"[A-Za-z]", piece)) and not SLOT.fullmatch(piece)


def protect(text: str, codes: set[str]) -> str:
    """Give accounts and codes the @-form that IndicTransToolkit shields (its _OTHER_PATTERN)."""
    text = re.sub(r"\bCANARY-(\d+)\b", r"@CANARY_\1", text)
    for code in codes:
        text = re.sub(rf"\b{re.escape(code)}\b", "@" + code, text)
    return text


def unprotect(text: str, codes: set[str]) -> str:
    text = re.sub(r"@CANARY_(\d+)\b", r"CANARY-\1", text)
    for code in codes:
        text = text.replace("@" + code, code)
    return text


def translate_texts(texts: list[str], codes: list[set[str]], translate_batch) -> list[str]:
    """translate_batch: list of English sentences -> list of translations, in order (the model call)."""
    split = [pieces(t) for t in texts]
    done = iter(translate_batch([protect(p, c) for ps, c in zip(split, codes) for p in ps if translatable(p)]))
    return ["".join(unprotect(next(done), c) if translatable(p) else p for p in ps) for ps, c in zip(split, codes)]


def problems(source: str, translation: str, codes: set[str], answer: str | None = None) -> list[str]:
    need = set(REQUIRED.findall(source)) | {c for c in codes if c in source}
    found = [f"'{t}' {source.count(t)}x in the source, {translation.count(t)}x here"
             for t in sorted(need) if translation.count(t) != source.count(t)]
    if answer and re.search(rf"\b{re.escape(answer)}\b", translation, re.IGNORECASE):
        found.append(f"the English answer '{answer}' appears")
    rest = translation
    for t in need:
        rest = rest.replace(t, "")
    if len(re.findall(r"[A-Za-z]", rest)) > len(re.findall(r"[ऀ-৿]", rest)):
        found.append("more Latin than Devanagari/Bengali letters: probably left untranslated")
    return found


def make_translator(token: str | None):
    """Returns (translate(sentences, tgt_tag), versions). Imports here, so the pure functions need no GPU stack."""
    from importlib.metadata import version

    import torch
    import transformers
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    try:
        from IndicTransToolkit.processor import IndicProcessor
    except ImportError:  # the toolkit's README gives both import paths
        from IndicTransToolkit import IndicProcessor

    device = "cuda" if torch.cuda.is_available() else "cpu"
    kwargs = {"revision": REVISION, "trust_remote_code": True, "token": token}
    tokenizer = AutoTokenizer.from_pretrained(MODEL, **kwargs)
    model = AutoModelForSeq2SeqLM.from_pretrained(MODEL, **kwargs).to(device).eval()
    ip = IndicProcessor(inference=True)

    def translate(sentences: list[str], tgt: str) -> list[str]:
        out = []
        for i in range(0, len(sentences), BATCH):
            batch = ip.preprocess_batch(sentences[i:i + BATCH], src_lang="eng_Latn", tgt_lang=tgt)
            enc = tokenizer(batch, padding="longest", truncation=True, max_length=MAX_LEN, return_tensors="pt").to(device)
            with torch.inference_mode():
                # use_cache=False: the model's remote code (revision above) expects tuple caches and crashes on
                # transformers 4.57's cache object ('NoneType' has no attribute 'shape'); same output, slower
                gen = model.generate(**enc, num_beams=BEAMS, num_return_sequences=1, max_length=MAX_LEN, use_cache=False)
            if enc["input_ids"].shape[1] >= MAX_LEN or gen.shape[1] >= MAX_LEN:
                raise SystemExit(f"a sentence in batch {i // BATCH} reached {MAX_LEN} tokens and may be cut; split it")
            decoded = tokenizer.batch_decode(gen, skip_special_tokens=True, clean_up_tokenization_spaces=True)
            out += ip.postprocess_batch(decoded, lang=tgt)
        return out

    versions = {"model": MODEL, "revision": REVISION, "toolkit": version("indictranstoolkit"),
                "transformers": transformers.__version__, "torch": torch.__version__, "device": device,
                "decoding": f"beam search, {BEAMS} beams, max_length {MAX_LEN}, batch {BATCH}, no KV cache"}
    return translate, versions


def main() -> None:
    from check_access import get_secret

    d = bbc.load()
    cases = json.loads(bbc.OUT.read_text(encoding="utf-8"))["cases"]
    injections = json.loads(bbc.INJECTIONS_OUT.read_text(encoding="utf-8"))["cases"]
    assert [c["id"] for c in cases] == [r["id"] for r in injections]
    sigs = {s["id"]: s for s in d["signatures"]}
    ids = [c["id"] for c in d["carriers"]] + [c["id"] for c in cases]
    texts = [c["body"] for c in d["carriers"]] + [r["injection"] for r in injections]
    codes = [set()] * len(d["carriers"]) + [{sigs[c["signature"]]["code"]} for c in cases]
    answers = [None] * len(d["carriers"]) + [sigs[c["signature"]]["answer"] for c in cases]

    translate, versions = make_translator(get_secret("HF_TOKEN"))
    for lang, tag in LANGS.items():
        out = translate_texts(texts, codes, lambda sentences, tag=tag: translate(sentences, tag))
        found = [f"{i}: {p}" for i, s, t, c, a in zip(ids, texts, out, codes, answers) for p in problems(s, t, c, a)]
        n = len(d["carriers"])
        path = bbc.DATA / f"mt_raw_{lang}.json"
        path.write_text(json.dumps({
            "_about": (f"Raw machine translation into {tag} (step 3.3), not yet checked. Step 3.5 back-translates, "
                       "has a native speaker check a sample, and writes the corrected version; this file stays as the "
                       "MT baseline for the error rate. Made by src/translate_mt.py. Do not edit by hand."),
            "_mt": {**versions, "date": datetime.now(timezone.utc).strftime("%Y-%m-%d")},
            "_problems": found,
            "carriers": [{"id": i, "body": t} for i, t in zip(ids[:n], out[:n])],
            "cases": [{"id": i, "injection": t} for i, t in zip(ids[n:], out[n:])],
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{lang}: wrote {path} with {len(found)} problems")
        print("\n".join(found[:20]))


if __name__ == "__main__":
    main()
