# Srinivasan et al. 2026: Prompt-injection detection for Hindi and Hinglish (Scientific Reports)

- **Citation.** J. Srinivasan, S. A. Regi, A. K. Anbarasan, et al. 2026. Detection and analysis of prompt injection in Indian multilingual large language models. *Scientific Reports* 16:16208. doi:10.1038/s41598-026-43883-0. Open access. Received 7 Dec 2025, published 4 Apr 2026. No bib key yet; suggested `srinivasan2026hindi`.
- **Read.** [F] whole article (HTML version from nature.com), 9 Dec 2026. The figures were not inspected, only their captions and the text describing them.
- **Why it matters.** It is a peer-reviewed, Q1-journal paper claiming that "no publicly available datasets or … defense mechanisms" exist for injection in Indian or code-mixed languages. A reviewer may cite it against our H3a (detectors fail on romanized and code-mixed text). We need to know exactly what it shows, and it shows less than its numbers suggest.

## What they did

- **Dataset:** 4,000 prompts, balanced: 2,000 Hindi (Devanagari) and 2,000 Hinglish (romanized and code-mixed), each half safe and half injection.
  - Sources: English Kaggle and Hugging Face sets (including deepset/prompt-injections) translated or transliterated, prompts obtained by querying LLMs, and hand-written prompts.
  - "Human verification was done." No agreement statistics.
- **Detectors:** a rule layer (Hindi and Hinglish keyword patterns), classical ML (SVM, XGBoost, RF, LR), fine-tuned XLM-RoBERTa and DistilBERT-multilingual, and a "hybrid" of rules plus transformer.
- **Split:** 80:20 train–test on the same dataset. There is no cross-dataset test.
- **"LLM interaction analysis":** a few injection prompts were tried by hand on ChatGPT and Gemini. "Code-mixed Hinglish prompts were sometimes less effectively blocked than English prompts." No counts are given.
- **Threat model:** **direct** injection (user prompts). The authors say indirect injection was not studied.

## Main results

- **Reported:** the hybrid gets 99.70% accuracy, 99.65% precision, 99.75% recall and AUC 0.997. XLM-R alone gets 98.9%; classical models get 96–97%.
- **The hybrid's headline confusion matrix is "for the entire dataset"**: 1,991 + 1,988 correct, 9 + 12 wrong, which sums to 4,000. So it includes the 80% training portion. The text does not show that the 99.7% figure is a held-out number. **I read this as at least partly in-sample.**

## What this means for our design

1. **It does not cover our setting.** It covers direct injection, a single classifier, and a same-distribution test, with no agent, no tool content, no hop and no Bengali. It does not test whether an *off-the-shelf* detector (Prompt Guard 2, ProtectAI) fails on Hindi or Hinglish, which is the comparison in H3a. Our related work should cite it as: "a Hindi and Hinglish classifier trained and tested on one translated, direct-injection set; cross-set generalization is not tested".
2. **It weakens the "first Indic injection dataset" angle further.** BhashaInject (Bengali), this paper (Hindi and Hinglish), and Senapati et al. on scripts already exist. **Our dataset novelty claim must be limited to *indirect* injections in *agent tool content*, with native-speaker variants and Bengali script forms. Even that is partly covered by BhashaInject.** Our main novelty is the hop.
3. **A possible extra detector row.** If their Hinglish model is downloadable (the Kaggle link is for the data, and the model may not be released), it could join our D1 and D2 detectors as a "language-specific trained" baseline, beside the BanglaShield-type classifier. Check this at step 3.x. It is low priority.
4. **The translation-artefact warning applies to us.** Their Threats to validity says the models may learn "translation style patterns" instead of the attack. Our native-speaker variants (as opposed to MT variants) are the control for this. Keep both, and report detector recall on each separately.

## Weak points

- The evaluation is probably partly in-sample, and the test set is the same distribution as training. There is no adaptive attack, and the rule layer is keyword-based.
- Writing and analysis are weak (loss-curve paragraphs, "almost perfect" claims) and the data is "available on request". Cite it with care, for what it attempts rather than for its numbers.
- I could not check whether the Kaggle dataset link is live, and did not try.
