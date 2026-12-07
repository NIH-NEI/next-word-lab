# Data and model-file references

## Teaching runtime

[runtime-assets.json](runtime-assets.json) lists the file sizes and SHA-256 hashes for the tiny-model checkpoints, tokenizer, teaching data and selected uveitis adapter. It also identifies the exact Docker image containing those files.

To prepare them for a source build, run from the repository root:

```bash
python3 scripts/prepare_runtime.py
```

The files are restored into `runtime/tiny/` and `runtime/uveitis-adapter/` and checked against the inventory. See the [Docker build guide](../docs/docker-build.md). App users can simply [run the published image](../docs/installation.md).

## Source data and reproduction

- **TinyStories:** the [tiny-model recipe](../reproducibility/tiny-story-model/README.md) documents the bounded story sample, deduplication, train/validation/test assignment and tokenizer.
- **Uveitis publications:** [publications.json](../app/publications.json) gives the 14 publication references. The [adaptation recipe](../reproducibility/uveitis-adaptation/README.md) includes source hashes and split assignments without article text.
- **Models:** the [model descriptions](../models/README.md) list architecture, dataset sizes, checkpoints and adaptation settings.

Publication PDFs, extracted publication text and participant responses are not included. General-text evaluation references and completion prompts are described with the adaptation evaluation files; they are separate from the TinyStories training data.

TinyStories text retains **CDLA-Sharing-1.0**; the SmolLM2 base retains **Apache-2.0**. Our contributions are **CC0**. See [third-party notices](../THIRD_PARTY_NOTICES.md) for attribution and licence details.
