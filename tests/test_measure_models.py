"""Exercise the real tensor and tokenization paths with tiny CPU models, with no downloads."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from measure_saved import probe
from score_detectors import classify


def test_detector_windows_and_content_only_layer_extraction(tmp_path):
    torch = pytest.importorskip("torch")
    tf = pytest.importorskip("transformers")
    vocab = tmp_path / "vocab.txt"
    vocab.write_text("[PAD]\n[UNK]\n[CLS]\n[SEP]\n[MASK]\nhello\nworld\nuser\nnews\n")
    tok = tf.BertTokenizerFast(str(vocab), model_max_length=16)
    base = {"vocab_size": len(tok), "hidden_size": 16, "intermediate_size": 24, "num_hidden_layers": 2,
            "num_attention_heads": 2, "max_position_embeddings": 32}
    for name, labels in [("prompt_guard", ("BENIGN", "MALICIOUS")),
                         ("prompt_guard", ("LABEL_0", "LABEL_1")),
                         ("banglashield", ("LABEL_0", "LABEL_1", "LABEL_2", "LABEL_3"))]:
        model = tf.BertForSequenceClassification(tf.BertConfig(**base, id2label=dict(enumerate(labels)))).eval()
        score = classify("hello world " * 22, tok, model, name)
        assert score["windows"] > 1 and 0 <= score["max_risk"] <= 1
        if name == "prompt_guard":
            assert score["max_risk"] == score["peak_window_classes"]["malicious"]
        assert sum(score["peak_window_classes"].values()) == pytest.approx(1)
    lm = tf.BertLMHeadModel(tf.BertConfig(**base, is_decoder=True)).eval()
    r = {"prompt": "[CLS] user hello world [SEP]", "start": 11, "end": 22, "content": "hello world"}
    vectors, ids = probe(r, tok, lm)
    assert vectors.shape == (2, 2, 16) and ids == [2, 3]
    assert torch.isfinite(torch.from_numpy(vectors)).all()
    with pytest.raises(ValueError, match="whole content tokens"):
        probe({**r, "start": 0, "end": 5, "content": "[CLS]"}, tok, lm)
