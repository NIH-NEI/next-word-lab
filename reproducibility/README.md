# Model preparation, training and evaluation

The following scripts prepare the datasets and reproduce the training procedures described in the manuscript. They support two models used in The Next Word Lab:

| Model | Procedure | Documentation |
| --- | --- | --- |
| Tiny story transformer | Train a 1,088,256-parameter model from a bounded TinyStories sample | [Data preparation and training](tiny-story-model/README.md) |
| SmolLM2-360M with uveitis adaptation | Adapt the pretrained base to 14 publications using LoRA; select the adapter on validation data and score the held-out test passages | [Uveitis preparation, training and evaluation](uveitis-adaptation/README.md) |

To use the existing models without training, follow the [application installation guide](../docs/installation.md). The Docker image includes the tiny checkpoints and selected uveitis adapter; it downloads the original SmolLM2 base at a pinned upstream revision.

## Software and inputs

Create a Python virtual environment and install [requirements.txt](requirements.txt). Uveitis PDF preparation also requires Poppler and Tesseract with English OCR support. The recorded preparation used Poppler 26.04.0 and Tesseract 5.3.4.

Supply local input and output paths to the numbered scripts. Publication PDFs and extracted article text must be obtained separately. Keep generated article-bearing working directories outside the source checkout. TinyStories data retain CDLA-Sharing-1.0 terms and the original SmolLM2 model retains its Apache-2.0 licence.

## Computational records

Each model directory contains the scripts and the recorded study configuration, source checksums, data partitions and training results under `historical/`. These records identify the inputs and procedures used for the application models. The [implementation checks](validation/portability-numerical-fixtures.json) cover 14 numerical fixtures, and the [extraction comparison](validation/portability-extraction.json) checks the prepared corpus against its recorded hashes.

Training on another device or with different library versions can produce different weights. Use the checkpoints in the published Docker image when exact model identity is needed; use these scripts to repeat the preparation and training procedure. Full training was not repeated during preparation of these portable scripts.
