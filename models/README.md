# Models used in The Next Word Lab

The app uses a tiny transformer trained on short stories and a larger pretrained model paired with a uveitis adapter. The paper activity is a separate, simplified calculation. See [How the calculations work](../docs/architecture.md) for the bridge between them.

## 1. Tiny story transformer

| Setting | Value |
| --- | --- |
| Architecture | Causal decoder-only transformer; tied input/output embeddings |
| Adjustable parameters | 1,088,256 |
| Text-piece list | 2,048 byte-level BPE pieces; tokenizer trained locally |
| Numbers per piece | 128 |
| Processing layers | 4 pre-normalized blocks |
| Attention heads | 4 per layer; 32 numbers per head |
| Reading window | 256 pieces |
| Training batch | 16 stretches × 256 next-piece targets = 4,096 targets per update |
| Saved checkpoints | Updates 0, 100, 500, 1,000, 2,000, 3,000 and 10,000 |

The dataset comes from a bounded 19,999,583-byte prefix of `TinyStoriesV2-GPT4-train.txt`. Preparation retained **24,347 complete, deduplicated stories**, assigned by deterministic SHA-256 buckets to **21,962 training, 1,194 validation and 1,191 test stories**.

Training first reached 3,000 updates, then resumed to 10,000 with a revised cosine learning-rate schedule. The Learning lab displays the saved checkpoints and learning records. Validation cross-entropy at checkpoint 10,000 was 2.1061 nats per token; recorded test loss was 2.0626 across six seeded random batches. Lower error means better prediction of these text pieces, not verified factual knowledge.

The [training recipe](../reproducibility/tiny-story-model/README.md) documents preparation, tokenizer training and model training. Re-running a recipe with the same seed is not guaranteed to regenerate byte-identical checkpoints; the supplied file hashes identify the checkpoints used by the app.

Source story text retains **CDLA-Sharing-1.0**. Our model contributions are provided under **CC0**.

## 2. SmolLM2-360M base

| Setting | Value |
| --- | --- |
| Original model | [HuggingFaceTB/SmolLM2-360M](https://huggingface.co/HuggingFaceTB/SmolLM2-360M) |
| Pinned revision | `f8027fd0eaeea54caa13c31d31b9fdc459c38b49` |
| Base parameters | 361,821,120 |
| Text-piece list | 49,152 pieces |
| Numbers per piece | 960 |
| Processing layers | 32 |
| Attention | 15 query heads sharing 5 key/value groups per layer; 64 numbers per head |
| Native reading window | 8,192 pieces |
| Reading window used in this app | Last 256 pieces |
| Licence | Apache-2.0 |

The base weights are not committed to Git or embedded in the app image. The app downloads the pinned revision once, verifies its files and reuses the local Docker volume. See [installation](../docs/installation.md) and [offline use](../docs/offline-use.md).

## 3. Uveitis-adapted SmolLM2-360M

The adaptation uses **14 Caspi-associated publications from 1990–2015**. These are not all first-author papers. The PDFs were extracted, cleaned and organized into 551 prose chunks; related chunks were grouped before assigning **437 training, 58 validation and 56 test chunks**.

| Setting | Value |
| --- | --- |
| Method | Low-rank adaptation (LoRA); base weights frozen |
| LoRA rank / alpha / dropout | 16 / 32 / 0 |
| Adapted projections | Query, key, value, attention output, and three feed-forward projections in all 32 layers |
| Adjustable adapter parameters | 8,683,520; 2.40% of the base count |
| Training | 8 passes; 74 updates per pass; effective batch 4 |
| Optimizer / learning rate | AdamW / 0.0001 |
| Selected checkpoint | Pass 6, update 444; lowest validation bits per byte |
| Selected adapter SHA-256 | `f705f980857070b21c758d4d1fc9130425bfadd442efd582a9059d815c0f003a` |

On 56 held-out uveitis chunks containing 9,678 target pieces, cross-entropy decreased from **2.7632 to 2.3326 nats per piece**. This measures prediction of specialist text. It does not establish scientific correctness or clinical suitability.

The split holds out passages within the source collection, not entirely new papers. Possible pretraining overlap, extraction errors, one training seed and demonstration prompts chosen after model inspection limit interpretation. The [adaptation recipe](../reproducibility/uveitis-adaptation/README.md) documents extraction, grouping, training, selection and evaluation.

## Files and licences

The Docker image supplies the tiny-model checkpoints, teaching sample and selected uveitis adapter. For a source build, [prepare_runtime.py](../scripts/prepare_runtime.py) restores those files from the pinned image and verifies [their inventory](../data/runtime-assets.json). Large runtime files remain outside Git tracking.

The [publication bibliography](../app/publications.json) is included; source PDFs and extracted publication texts are not redistributed. Researchers reproducing adaptation provide their own authorized copies. Our contributions are CC0, while upstream model, data and dependency licences remain in force; see [third-party notices](../THIRD_PARTY_NOTICES.md).
