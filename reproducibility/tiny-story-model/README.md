# Tiny story transformer

The Learning lab uses a causal transformer trained from scratch on short synthetic stories. Participants can inspect saved checkpoints and follow how a supplied stretch of text produces next-piece scores.

| Setting | Value |
| --- | --- |
| Adjustable parameters | 1,088,256 |
| Vocabulary | 2,048 byte-level BPE pieces |
| Numbers per piece | 128 |
| Processing layers | 4 |
| Attention heads per layer | 4; 32 numbers per head |
| Reading window | 256 pieces |
| Training batch | 16 randomly located stretches |
| Final training step | 10,000 updates |

## 1. Set up the environment

From the repository root:

```bash
python3 -m venv .venv-research
source .venv-research/bin/activate
python -m pip install -r reproducibility/requirements.txt
```

The following examples write to `/local/story-study`. Replace this with your own working directory outside the source checkout. On Windows, use the virtual environment’s `Scripts` activation command or WSL.

## 2. Prepare the stories and tokenizer

```bash
python reproducibility/tiny-story-model/scripts/01_prepare_stories.py \
  --data-dir /local/story-study
```

The script downloads up to 20,000,000 bytes of TinyStories V2, removes an incomplete final story, excludes stories shorter than 100 characters, and removes exact duplicates. Whole-story SHA-256 buckets assign approximately 90% of the stories to training, 5% to validation and 5% to testing. The tokenizer is trained on training stories only, with a 2,048-piece target and minimum frequency 3.

The recorded sample contains 19,999,583 bytes and 24,347 stories:

| Partition | Stories | Use |
| --- | ---: | --- |
| Training | 21,962 | Adjust model weights |
| Validation | 1,194 | Monitor prediction error during training |
| Test | 1,191 | Score the completed training run |

The original trimmed source SHA-256 is checked by default:

```text
d2d7c45abf2b976440a2e9fad4882bb4506daa7c62ba2c9c2603c331f35805c9
```

The source URL follows `resolve/main`; the checksum identifies the recorded sample. To use a previously downloaded sample, add `--source-file /local/source-sample.txt`. A different upstream sample fails the default check. To run a new experiment with different source content, supply its own `--expected-source-sha256`. The [data manifest](historical/data_manifest.json) records the preparation rules, sample identity and data terms.

## 3. Train the model

The saved application model was trained to 3,000 updates and then continued to 10,000:

```bash
python reproducibility/tiny-story-model/scripts/02_train_model.py \
  --data-dir /local/story-study --steps 3000 --device cpu

python reproducibility/tiny-story-model/scripts/02_train_model.py \
  --data-dir /local/story-study --steps 10000 --resume --device cpu
```

`--steps` sets the final update number. Each update uses 16 stretches containing 256 next-piece targets each, or 4,096 targets per update. Their starting positions are sampled from the joined training stories. Validation and test streams are kept separate from weight updates.

Training uses AdamW, an initial learning-rate scale of 0.001, weight decay 0.1, warmup, a cosine schedule and gradient clipping at 1.0. Choose `--device cpu`, `mps` or `cuda` for your hardware. The study used an Apple M2 Max with MPS; CPU execution repeats the procedure on different hardware.

The two training invocations use schedules ending at 3,000 and 10,000 respectively. Starting a fresh 10,000-update run therefore follows a different schedule. The resume option restores model and optimizer state but resets the random generators at invocation start. Device arithmetic, library versions and tokenizer tie handling can also affect the result. Use the packaged checkpoints when exact weights are required.

## Scripts and outputs

| File | Purpose |
| --- | --- |
| [01_prepare_stories.py](scripts/01_prepare_stories.py) | Download and prepare stories; save the tokenizer, partitions and `data_manifest.json` |
| [our_model.py](scripts/our_model.py) | Define the transformer architecture |
| [02_train_model.py](scripts/02_train_model.py) | Train, save checkpoints, monitor validation error and score the test stream |
| [data_manifest.json](historical/data_manifest.json) | Record source checksum, split counts and TinyStories terms |
| [training_report.json](historical/training_report.json) | Record training configuration, prediction errors and test result |

The interactive drawings and recorded forward passes are supplied separately with the application’s runtime assets. The scripts here prepare the data and model used by those teaching views.
