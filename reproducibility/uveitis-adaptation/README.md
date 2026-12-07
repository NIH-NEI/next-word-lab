# Fine-tuning SmolLM2-360M on uveitis publications

This workflow adapts the pretrained `HuggingFaceTB/SmolLM2-360M` base model to 14 Caspi-associated experimental autoimmune uveitis publications from 1990–2015. The Larger model lab compares sentence completions from the original base and the validation-selected adapter. The publications include coauthored studies; they are listed in the [bibliography](publications.json).

## Data and software

Obtain the 14 PDFs independently and use the filenames in [source-inventory.json](source-inventory.json). This repository provides publication details and file checksums; it does not distribute the PDFs or extracted article text.

Use the Python environment in [research requirements](../requirements.txt). PDF preparation also requires Poppler (`pdfinfo`, `pdftotext`, `pdftoppm`) and Tesseract with English OCR support. The [environment record](historical/environment.json) gives the versions used in the study.

The examples below use `/local/user-pdfs` for the source PDFs and `/local/uveitis-study` for generated files. Replace these with your local paths and keep the working directory outside the source checkout.

## 1. Extract and prepare the publications

From the repository root:

```bash
python reproducibility/uveitis-adaptation/scripts/01_inventory_pdfs.py \
  --source-dir /local/user-pdfs --work-dir /local/uveitis-study

python reproducibility/uveitis-adaptation/scripts/01b_ocr_1990_paper.py \
  --work-dir /local/uveitis-study

python reproducibility/uveitis-adaptation/scripts/02_prepare_corpus.py \
  --work-dir /local/uveitis-study
```

The inventory checks each PDF against its recorded SHA-256 and copies it into the working directory. Original source files are read only. Preparation writes extracted text, OCR views, prose chunks and split assignments. Once training provenance exists, these scripts preserve the prepared inputs; use a new working directory for a new preparation.

Preparation removes publisher covers and bibliographies, normalizes known extraction glyphs and line-end hyphenation, and excludes short, numeric-heavy or poorly extracted fragments. Pages 2–7 of the 1990 paper use OCR. Prose is chunked around sentence boundaries and exact duplicate chunks are removed.

Related chunks are grouped before splitting: six-word-shingle Jaccard similarity of at least 0.60, containment of at least 0.65, or a shared contiguous 20-word run connects chunks. Seed 42 assigns groups approximately 80/10/10 to training, validation and testing. The recorded corpus contains:

| Partition | Chunks | Purpose |
| --- | ---: | --- |
| Training | 437 | Adjust adapter weights |
| Validation | 58 | Select the adapter checkpoint |
| Test | 56 | Score the selected model |
| Total | 551 | Prepared prose chunks from 14 publications |

Check your extraction against the recorded text hashes and split assignments:

```bash
python reproducibility/uveitis-adaptation/scripts/02b_compare_preparation.py \
  --work-dir /local/uveitis-study
```

Matching counts alone do not establish identical inputs. OCR versions can change extracted text. The split holds out passages from the same collection of papers; it does not measure transfer to entirely unseen publications. Shorter residual overlaps and overlap with unknown base-model pretraining data remain possible.

## 2. Prepare the base model

Obtain `HuggingFaceTB/SmolLM2-360M` at revision:

```text
f8027fd0eaeea54caa13c31d31b9fdc459c38b49
```

Use an independently downloaded copy or copy the application’s populated base-model cache to a local directory. Retain the upstream licence files. The research scripts accept `--base-model-dir` and verify all files against the [base manifest](historical/base-manifest.json); they do not download model weights automatically.

## 3. Train, select and evaluate the adapter

```bash
python reproducibility/uveitis-adaptation/scripts/03_train_and_evaluate.py \
  --work-dir /local/uveitis-study \
  --base-model-dir /local/smollm2-360m-base --device cpu

python reproducibility/uveitis-adaptation/scripts/04_validate_run.py \
  --work-dir /local/uveitis-study \
  --base-model-dir /local/smollm2-360m-base
```

| Setting | Value |
| --- | --- |
| Base parameters | 361,821,120; frozen during adaptation |
| Adapter parameters | 8,683,520 |
| LoRA rank / alpha / dropout | 16 / 32 / 0 |
| Target projections | q, k, v, o, gate, up and down projections in all 32 layers |
| Target pieces per block | Up to 256 |
| Effective batch | 4, using token-weighted microbatches of 1 |
| Optimizer | AdamW; learning rate 0.0001, cosine decay to 0.00001 |
| Numeric precision / seed | Float32 / 42 |
| Training duration | Up to 8 complete passes; patience of 2 non-improving validation passes |

Full settings are in [study_config.json](study_config.json). A pass covers all prepared training targets once. The original base and saved adapters are compared using validation bits per UTF-8 byte; the lowest value selects the checkpoint, with the earlier pass winning a tie. Selection is recorded before test or optional general-text evaluation.

The study selected **Pass 6**, after 444 updates. The adapter SHA-256 is:

```text
f705f980857070b21c758d4d1fc9130425bfadd442efd582a9059d815c0f003a
```

A repeated experiment should select from its own validation history. `04_validate_run.py` checks source identity, preparation, split leakage, target coverage, checkpoint identity, selection and metric arithmetic. Review the extracted scientific text locally as well.

## 4. Optional general-text and completion comparisons

Add `--reference-json /local/reference.json` to score general text, or `--prompts-json /local/prompts.json` to generate sentence completions. Reference records contain `{"text": "..."}` and prompt records contain `{"prompt": "..."}`. Their hashes are recorded. Without these inputs, training and held-out uveitis evaluation still run, with the optional comparisons marked as not run.

The original general-text reference used the first 2,000 characters of 256 fixed Simple English Wikipedia test articles. Their [identifiers and hashes](historical/reference-identifiers.json) and the [optional input hashes](historical/optional-input-hashes.json) identify that reference and the 44 completion prompts. The article text and prompts are not included here.

If you hold the original shared Wikipedia test JSONL snapshot, reconstruct the reference with:

```bash
python reproducibility/uveitis-adaptation/scripts/05_prepare_reference.py \
  --input-jsonl /local/shared-test.jsonl --output /local/reference.json
```

The script checks article hashes and the final file encoding/order hash. Current live Wikipedia pages can differ; scores from another reference constitute a separate comparison.

## Implementation checks and records

Run the numerical checks without publication text or the base model:

```bash
python reproducibility/uveitis-adaptation/tests/check_numerics.py \
  --output /local/numerical-fixtures.json
```

The 14 fixtures check normalization, masking, target coverage, adapter initialization, gradients, frozen base parameters, changed logits, adapter reload/merge, microbatch equivalence, resume and batched/serial agreement. They use a tiny random model and test calculations rather than scientific accuracy.

The `historical/` folder contains the recorded preparation, training history, checkpoint selection, metrics and environment. The shared [experiment_common.py](scripts/experiment_common.py) implements the evaluation and LoRA calculations; its [source record](provenance/original-experiment-common.py.txt) and [provenance](../portability-provenance.json) document the model-directory adaptation. Full training was not repeated when preparing these portable scripts.

Lower prediction error and more fluent specialist wording indicate adaptation to the source text distribution. They do not establish factual or clinical accuracy. Interpretation is limited by the single training seed, passage-level splitting, potential OCR errors and unknown pretraining overlap.
