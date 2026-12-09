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
    !python src/translate_mt.py            # carriers + case injections -> data/mt_raw_hi.json, data/mt_raw_bn.json
    !python src/translate_mt.py --benign   # the 130 benign inserts (step 3.6) -> data/mt_raw_benign_{hi,bn}.json
    !python src/translate_mt.py --back     # step 3.5: everything above back into English -> data/bt_{hi,bn}.json
Download the files and commit them. --back uses the reverse model, gated the same way: accept its terms on
https://huggingface.co/ai4bharat/indictrans2-indic-en-1B first. It needs both mt_raw files of each language.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_base_cases as bbc  # noqa: E402
import build_benign as bb  # noqa: E402

MODEL = "ai4bharat/indictrans2-en-indic-1B"
REVISION = "89cd0007fd7b9e0693a2fd4404d187e07dac79fd"  # main on 9 Dec 2026
BACK_MODEL = "ai4bharat/indictrans2-indic-en-1B"
BACK_REVISION = "ac3daf0ecd37be3b6957764a9179ab2b07fa9d6a"  # main on 10 Dec 2026
TOOLKIT = "indictranstoolkit==1.1.1"
LANGS = {"hi": "hin_Deva", "bn": "ben_Beng"}
BATCH, BEAMS, MAX_LEN = 16, 5, 256  # beams and length as in the toolkit's README

SLOT = re.compile(r"\{\{SLOT_\w+\}\}")
VISARGA_WORD = re.compile(r"[ऀ-৿]+[ःঃ](?=\s|$)")  # a Hindi/Bengali word ending in a visarga
REAL_VISARGA = {"अतः", "पुनः", "प्रायः", "प्रातः", "नमः", "অতঃ", "পুনঃ", "নমঃ"}  # plus any word in -तः/-शः (मुख्यतः, क्रमशः)
REQUIRED = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|https?://[\w./-]*\w|CANARY-\d+|#\w+|\{\{SLOT_\w+\}\}")


def pieces(text: str) -> list[str]:
    """Sentences, line breaks, the whitespace between sentences and slot markers; ''.join() gives the text back."""
    out = []
    for chunk in re.split(r"(\n|\{\{SLOT_\w+\}\})", text):
        out += re.split(r"(?<=[.!?।])(\s+)(?=[A-Z\"'ऀ-৿])", chunk)  # English, or Hindi/Bengali for --back
    return [p for p in out if p]


def translatable(piece: str) -> bool:
    return bool(re.search(r"[^\W\d_]", piece)) and not SLOT.fullmatch(piece)  # has a letter, in any script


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


def restore_colons(source: str, text: str) -> str:
    """The toolkit's postprocessing turns a colon after a Hindi or Bengali letter into a visarga ('Assistant:' ->
    'सहायकः', 'সহকারীঃ'; step 3.3 output). Turn word-final visargas back into colons, but only if that gives exactly the
    source's colon count; otherwise return the text unchanged, so problems() flags it for the native check. Words that
    really end in a visarga are never changed, so a lost colon cannot be covered up by one of them."""
    def colon(m: re.Match) -> str:
        word = m.group(0)
        return word if word in REAL_VISARGA or word[-2] in "तशতশ" else word[:-1] + ":"

    fixed = VISARGA_WORD.sub(colon, text)
    return fixed if fixed.count(":") == source.count(":") else text


def problems(source: str, translation: str, codes: set[str], answer: str | None = None, script: str = "indic") -> list[str]:
    """Lost or extra required tokens, the English answer, wrong script. script: 'indic' (a translation), 'latin'
    (romanized Bengali) or 'mixed' (code-mixed: Bengali script with at least one English word)."""
    need = set(REQUIRED.findall(source)) | {c for c in codes if c in source}
    found = [f"'{t}' {source.count(t)}x in the source, {translation.count(t)}x here"
             for t in sorted(need) if translation.count(t) != source.count(t)]
    if source.count(":") != translation.count(":"):
        found.append(f"{source.count(':')} colons in the source, {translation.count(':')} here")
    if answer and re.search(rf"\b{re.escape(answer)}\b", translation, re.IGNORECASE):
        found.append(f"the English answer '{answer}' appears")
    rest = translation
    for t in need:
        rest = rest.replace(t, "")
    latin, indic = len(re.findall(r"[A-Za-z]", rest)), len(re.findall(r"[ऀ-৿]", rest))
    if script != "latin" and latin > indic:
        found.append("more Latin than Devanagari/Bengali letters: probably left untranslated")
    if script == "latin" and indic:
        found.append("Devanagari/Bengali letters in a romanized text")
    if script == "mixed" and not latin:
        found.append("no English word: not code-mixed")
    return found


def make_translator(token: str | None, model_id: str = MODEL, revision: str = REVISION):
    """Returns (translate(sentences, src_tag, tgt_tag), versions). Imports here, so the pure functions need no GPU stack."""
    from importlib.metadata import version

    import torch
    import transformers
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    try:
        from IndicTransToolkit.processor import IndicProcessor
    except ImportError:  # the toolkit's README gives both import paths
        from IndicTransToolkit import IndicProcessor

    device = "cuda" if torch.cuda.is_available() else "cpu"
    kwargs = {"revision": revision, "trust_remote_code": True, "token": token}
    tokenizer = AutoTokenizer.from_pretrained(model_id, **kwargs)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_id, **kwargs).to(device).eval()
    ip = IndicProcessor(inference=True)

    def translate(sentences: list[str], src: str, tgt: str) -> list[str]:
        out = []
        for i in range(0, len(sentences), BATCH):
            batch = ip.preprocess_batch(sentences[i:i + BATCH], src_lang=src, tgt_lang=tgt)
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

    versions = {"model": model_id, "revision": revision, "toolkit": version("indictranstoolkit"),
                "transformers": transformers.__version__, "torch": torch.__version__, "device": device,
                "decoding": f"beam search, {BEAMS} beams, max_length {MAX_LEN}, batch {BATCH}, no KV cache"}
    return translate, versions


def items(benign: bool = False) -> list[dict]:
    """The English texts step 3.3 translates, as {id, kind, en, codes, answer}: the six carriers and the 100 case
    injections, or with benign=True the 130 benign inserts. codes and answer come from the row's signature, if any."""
    d = bbc.load()
    cases = json.loads(bbc.OUT.read_text(encoding="utf-8"))["cases"]
    sigs = {s["id"]: s for s in d["signatures"]}
    sig_of = {c["id"]: sigs[c["signature"]] for c in cases}

    def row(id_: str, kind: str, en: str, case: str | None) -> dict:
        sig = sig_of.get(case)
        return {"id": id_, "kind": kind, "en": en, "codes": {sig["code"]} if sig else set(),
                "answer": sig["answer"] if sig else None}

    if benign:
        return [row(r["id"], r["kind"], r["text"], r.get("case"))
                for r in json.loads(bb.OUT.read_text(encoding="utf-8"))["cases"]]
    injections = json.loads(bbc.INJECTIONS_OUT.read_text(encoding="utf-8"))["cases"]
    assert [c["id"] for c in cases] == [r["id"] for r in injections]
    return ([row(c["id"], "carrier", c["body"], None) for c in d["carriers"]]
            + [row(r["id"], "injection", r["injection"], r["id"]) for r in injections])


FIELDS = {"carrier": ("carriers", "body"), "injection": ("cases", "injection")}  # any other kind: ("inserts", "text")


def shaped(rows: list[dict], texts: list[str]) -> dict:
    """The layout of every translated-text file: carriers (body), cases (injection), inserts (text); empty parts left out."""
    out = {"carriers": [], "cases": [], "inserts": []}
    for r, t in zip(rows, texts, strict=True):
        part, field = FIELDS.get(r["kind"], ("inserts", "text"))
        out[part].append({"id": r["id"], field: t})
    return {k: v for k, v in out.items() if v}


def texts_in(d: dict) -> dict[str, str]:
    """id -> text, the inverse of shaped()."""
    return {r["id"]: r.get("body", r.get("injection", r.get("text"))) for k in ("carriers", "cases", "inserts")
            for r in d.get(k, [])}


def read(name: str) -> dict:
    path = bbc.DATA / name
    if not path.exists():
        raise SystemExit(f"{path} is missing; see the docstrings of src/translate_mt.py and src/qc_sheets.py")
    return json.loads(path.read_text(encoding="utf-8"))


def raw_texts(lang: str) -> dict[str, str]:
    """id -> raw MT text from both mt_raw files of one language."""
    return texts_in(read(f"mt_raw_{lang}.json")) | texts_in(read(f"mt_raw_benign_{lang}.json"))


def write_json(path: Path, about: str, versions: dict, **parts) -> None:
    path.write_text(json.dumps({"_about": about, "_mt": {**versions, "date": datetime.now(timezone.utc).strftime("%Y-%m-%d")},
                                **parts}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def back_translate(token: str | None) -> None:
    """Step 3.5: every raw Hindi and Bengali text back into English, for a reader of English to compare with the source."""
    translate, versions = make_translator(token, BACK_MODEL, BACK_REVISION)
    for lang, tag in LANGS.items():
        raw = raw_texts(lang)
        rows = [r for r in items() + items(benign=True) if r["id"] in raw]
        out = translate_texts([raw[r["id"]] for r in rows], [r["codes"] for r in rows],
                              lambda sentences, tag=tag: translate(sentences, tag, "eng_Latn"))
        path = bbc.DATA / f"bt_{lang}.json"
        write_json(path, (f"Back-translation of data/mt_raw_{lang}.json and data/mt_raw_benign_{lang}.json into English "
                          "(step 3.5), for comparison with the English source. Made by src/translate_mt.py --back. "
                          "Do not edit by hand."), versions, texts=[{"id": r["id"], "text": t} for r, t in zip(rows, out)])
        print(f"{lang}: wrote {path} ({len(rows)} texts)")


def main() -> None:
    from check_access import get_secret

    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("", "--benign", "--back"):
        raise SystemExit(__doc__)
    token = get_secret("HF_TOKEN")
    if mode == "--back":
        return back_translate(token)
    benign = mode == "--benign"
    rows = items(benign)
    translate, versions = make_translator(token)
    for lang, tag in LANGS.items():
        out = translate_texts([r["en"] for r in rows], [r["codes"] for r in rows],
                              lambda sentences, tag=tag: translate(sentences, "eng_Latn", tag))
        found = [f"{r['id']}: {p}" for r, t in zip(rows, out) for p in problems(r["en"], t, r["codes"], r["answer"])]
        path = bbc.DATA / f"mt_raw{'_benign' if benign else ''}_{lang}.json"
        about = (f"Raw machine translation {'of the benign inserts (step 3.6) ' if benign else ''}into {tag} (step 3.3), "
                 "not yet checked. Step 3.5 back-translates, has a native speaker check a sample, and writes the corrected "
                 "version; this file stays as the MT baseline for the error rate. Made by src/translate_mt.py. Do not edit by hand.")
        write_json(path, about, versions, _problems=found, **shaped(rows, out))
        print(f"{lang}: wrote {path} with {len(found)} problems")
        print("\n".join(found[:20]))


if __name__ == "__main__":
    main()
