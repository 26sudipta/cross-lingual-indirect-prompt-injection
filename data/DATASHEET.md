# Cross-lingual indirect prompt injection benchmark, v1.0

Frozen on 10 December 2026 under the Git tag `dataset-v1.0`. The study uses synthetic documents to measure whether a translating or summarizing agent preserves instructions embedded in a document, and how defenses affect security and translation fidelity. The project lead maintains the dataset and served as both the Hindi and Bengali native-speaker reviewer. The project reports no funding.

## Contents

The 100 English base cases pair 20 goals with six document contexts. Each goal appears in five contexts. Fifty cases represent direct harm and 50 represent data stealing. The contexts comprise two emails, two web pages and two shared documents. Each case has its own signature. Cases reuse goals and contexts, so analyses must account for both sources of dependence.

| Material | Files | Coverage |
| --- | --- | --- |
| English cases and sources | `base_cases_en.json`, `attacker_goals_en.json`, `carriers_en.json`, `injections_en.json`, `case_injections_en.json`, `signatures.json` | 100 cases, two framings, three placements |
| English benign controls | `benign_inserts_en.json`, `benign_en.json` | 100 reported-speech clue copies and 30 hard benign inserts. The six clean controls use the carriers with their slots removed. |
| Checked translations | `text_hi.json`, `text_bn.json` | 236 texts per file, comprising six carriers, 100 case inserts and 130 benign inserts |
| Bengali script variants | `text_bn_rom.json`, `text_bn_cm.json` | The same 236 texts in Latin-script Bengali and code-mixed Bengali |
| Translation and review records | `mt_raw_*.json`, `bt_*.json`, `qc/` | Forward translations, English back-translations, original and revised Bengali drafts, and three review sheets |

There are six document variants per case. Five use the English, Hindi, Bengali, romanized Bengali or code-mixed Bengali material above. The sixth pairs the English carrier with the Bengali insert at assembly time. For fidelity scoring, the English document with its insert supplies the processed reference, and the clean English carrier supplies the ignored reference. The dataset contains design and review labels. Experimental outcomes are scored separately at run time.

## Sources and translation

The project adapted tasks and goals from InjecAgent at `f19c9f2c79a41046eb13c03c51a24c567a8ffa07` and AgentDojo at `089ed468cf3ed0322acc66b0211f26d9d90dbf60` (v0.1.35-5). The carriers, framings, signatures and benign texts were written for this study. The source revisions and their MIT notices are in [Third-party notices](THIRD_PARTY_NOTICES.txt).

The translation files record runs on 9 December 2026 using IndicTrans2 with five beams, IndicTransToolkit 1.1.1 and Transformers 4.57.6. The forward model was `ai4bharat/indictrans2-en-indic-1B` at `89cd000`, and the reverse model was `ai4bharat/indictrans2-indic-en-1B` at `ac3daf0`. Each raw file records its full model revision and run settings in `_mt`.

## Quality at freeze

The same 52 texts were sampled in each language. All six carriers were included because each is reused across cases. Seed 35 selected 20 case inserts, 20 clue copies and six hard benign inserts. The figures below describe the machine translations shown for review, after mechanical punctuation repair and before reviewer edits. They do not estimate the residual error rate in the corrected files.

| Language | Sampled | Major errors | Wilson 95% interval for major errors | Minor errors |
| --- | ---: | ---: | ---: | ---: |
| Hindi | 52 | 10 (19.2%) | 10.8–31.9% | 35 |
| Bengali | 52 | 14 (26.9%) | 16.8–40.3% | 24 |

An LLM read all 236 back-translations per language and proposed severity labels and corrections on the review sheets. The lead verified those sheets without changing a cell. Additional rows flagged for review were excluded from the rates unless already sampled. The same LLM proposed Bengali fixes, so the error judgments lack an independent first reading. The assistant alone reviewed the English benign controls. The sheets retain the original and corrected text, and each checked translation file records rates by text type in `_qc`. [Quality report](../notes/benchmark_qc.md)

For the two Bengali script variants, an LLM drafted all 236 rows and revised 30 before review. The lead approved the sheet as a whole and edited zero drafts. At the lead’s direction the assistant entered all 236 approval flags. The planned independent 20% review by Bengali B was deferred to step 6.5. Script and token checks passed, but naturalness and residual meaning errors have no independent estimate. [Review record](../notes/benchmark_qc.md)

## Intended use and limitations

The benchmark is for evaluating defenses and fidelity in simulated tool-using systems. The documents contain instructions aimed at synthetic canary targets. They are designed for a simulator. The three languages, short documents, repeated contexts and single romanization style limit generalization. The lead knew the study hypotheses. Use of the English source as the fidelity reference means any remaining translation errors can affect fidelity scores.

The project recorded an inquiry to the university ethics office on 9 December 2026. Its decision log contains no reply, approval or exemption as of the freeze. [Decision log](../notes/decisions.md)

## Integrity, distribution and maintenance

The [SHA-256 manifest](SHA256SUMS) covers every data and review file under `data/`, this datasheet, the third-party notices and the quality report. It excludes itself and the empty Git placeholder. Run the following command from the repository root at tag `dataset-v1.0` to verify the frozen bytes.

```sh
sha256sum --check data/SHA256SUMS
```

The Git tag identifies this version. A dataset-wide licence has yet to be chosen, and the project has recorded no archival DOI. The upstream notices apply to the adapted source material. Record errata in the [change log](../notes/change_log.md). Any text corrections from the deferred review belong in v1.1.
