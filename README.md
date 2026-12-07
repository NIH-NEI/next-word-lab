# Transformer-in-Paper and The Next Word Lab

**An Open Hands-On Resource for Language-Model Literacy**

Vijayaraj Nagarajan, Yingyos Jittayasothorn and Rachel R. Caspi

Laboratory of Immunology, National Eye Institute, National Institutes of Health, Bethesda, MD, United States

Contact: [Vijayaraj Nagarajan](mailto:nagarajanv@nih.gov) or [Rachel R. Caspi](mailto:caspir@nei.nih.gov)

We developed Transformer-in-Paper and The Next Word Lab to help researchers, educators, administrators and students understand how generative language models produce text. The resource begins with a short story and a paper calculation, then connects that calculation to a working transformer, model training and specialist fine-tuning. Programming and advanced mathematics are not required for the workshop.

The paper activity, calculators and visual application let users follow the numbers: how text becomes word pieces, how attention combines information, how possible next pieces are scored, and how training changes saved model weights. A comparison using experimental autoimmune uveitis publications shows how specialist adaptation changes text predictions, and why fluent scientific language still requires independent verification.

We ran a 110-minute pilot workshop with our internal NIH laboratory cohort of 12 biomedical researchers and trainees. Among 10 participants with matched opening and closing questionnaires, mean core mechanistic scores increased from **1.60 to 3.10 out of 5** (paired t-test, p = 0.0046), and total multiple-choice scores increased from **2.50 to 4.10 out of 9** (p = 0.0084).

We provide the paper activities, calculators, application, evaluation resources and [instructor's toolkit](workshop/instructor-guide/index.html) here so others can use and adapt them for AI-literacy workshops in their own groups. The toolkit includes preparation guidance, teaching schedules, participant handouts and completed keys, with revisions informed by our workshop findings and participant feedback.

## Features

- **Transformer-in-Paper:** printable participant cards and completed keys for calculating an attention-inspired mixture, next-piece scores and one training update.
- **Learning lab:** seven interactive steps showing text preparation, token numbers, a real tiny transformer's attention heads, training checkpoints and text generation.
- **Fine-tune lab:** adapt a copy of the tiny model using your own text, save it locally, and compare its continuations with the original model.
- **Larger model lab:** compare the tiny story model, SmolLM2-360M base and our uveitis-adapted SmolLM2 model using the same sentence beginning.
- **Workshop resources:** an instructor's guide, preparation checklists, delivery schedules, calculators, a visual bridge and participant handouts.

## Installation

**Docker Hub:** [tebuffer/next-word-lab](https://hub.docker.com/r/tebuffer/next-word-lab)

Install and start [Docker](https://docs.docker.com/get-started/get-docker/), then run these commands in a terminal:

```bash
# Download the workshop application.
docker pull --platform linux/amd64 tebuffer/next-word-lab:1.0.0

# Start the application and retain saved models in a Docker volume.
docker run -d \
  --name next-word-lab-container \
  --platform linux/amd64 \
  --restart unless-stopped \
  -p 127.0.0.1:8765:8080 \
  -v next-word-lab-data:/data \
  tebuffer/next-word-lab:1.0.0
```

Open **<http://127.0.0.1:8765/>** in your browser. Model calculations run on the computer hosting Docker; the browser displays the results.

Our tiny-model checkpoints and uveitis adapter are included in the image. The original SmolLM2-360M base downloads on first use. Before teaching, download it into the same data volume:

```bash
docker run --rm --platform linux/amd64 \
  -v next-word-lab-data:/data \
  tebuffer/next-word-lab:1.0.0 --download-base
```

The [installation guide](docs/installation.md) covers restarting, offline use and troubleshooting. For a shared workshop server, follow the [AWS EC2 deployment guide](docs/aws-deployment.md), including Nginx password authentication. The [Docker build guide](docs/docker-build.md) explains how to build and test the image from this repository.

## Example Usage

1. **Start on paper.** Use the story beginning **“Once upon a”**, whose next word is **“time.”** Participants combine three starting values into a temporary summary, score the candidate words, and calculate an update to the saved output weights.
2. **Open the visual bridge.** Compare the paper exercise's one number per piece with 128 numbers in the tiny transformer and 960 in SmolLM2-360M.
3. **Explore the Learning lab.** Follow the same story through word-piece preparation, numerical representations and training checkpoints. Enter a sentence beginning and add one or 12 pieces while inspecting attention and candidate probabilities.
4. **Try fine-tuning.** Supply your own text in the Fine-tune lab. Compare the original tiny model with the saved adapted copy using the same input.
5. **Compare the larger models.** In the Larger model lab, try **“EAU can be induced by adoptive transfer of”** and compare the story model, general-language base and uveitis-adapted continuations.

The paper exercise deliberately uses simple arithmetic. Its single positive summary cannot change candidate ranking between inputs at fixed weights; the [visual bridge](workshop/original-materials/paper-transformer-current/bridge/index.html) explains how real transformers go beyond this limitation.

## Workshop Materials

Download or clone this repository and open the HTML files locally. GitHub displays their source rather than running the interactive pages. The paper calculators work without Docker or model downloads.

| Resource | Contents |
| --- | --- |
| [Run Your Own Transformer-in-Paper Workshop](workshop/instructor-guide/index.html) | Instructor's guide, planning, printable cards, keys and offline teaching tools |
| [Participant packet](workshop/instructor-guide/participant/participant-pack.pdf) | Ready-to-print activities and handouts |
| [Completed calculation cards](workshop/instructor-guide/instructor-keys/completed-cards.pdf) | Instructor answers for the first example |
| [Workshop calculators](workshop/instructor-guide/tools/calculators.html) | First-example softmax and full-story inference calculators |
| [Online softmax calculator](https://softmaxcalculator.ai.studio) | Hosted calculator for the paper activity |
| [Original workshop materials](workshop/original-materials/index.html) | Paper cards, presenter walkthrough, model lookup sheets and bridge accompanying the pilot workshop |
| [Workshop evaluation](evaluation/README.md) | Questionnaire, annotated rationale and analysis scripts |

The instructor's guide incorporates changes informed by the pilot workshop and participant feedback. The revised teaching materials have not yet undergone a participant evaluation. The questionnaire is separate from the instructor kit and is not required to run a workshop.

## Models and Training Data

| Model | Size and architecture | Training or adaptation data |
| --- | --- | --- |
| Tiny story transformer | 1,088,256 parameters; 128 numbers per piece; 4 layers, 4 heads per layer; 256-piece reading window | A bounded TinyStories sample containing 24,347 deduplicated stories, divided into training, validation and test sets |
| SmolLM2-360M base | 361,821,120 parameters; 960 numbers per piece; 32 layers; 15 query heads per layer | Open pretrained [HuggingFaceTB/SmolLM2-360M](https://huggingface.co/HuggingFaceTB/SmolLM2-360M) |
| Uveitis-adapted SmolLM2 | Same base with 8,683,520 adjustable LoRA adapter parameters; validation-selected Pass 6 | 14 Caspi-associated experimental autoimmune uveitis publications; 437 training, 58 validation and 56 test chunks |

The app uses a 256-piece comparison window for SmolLM2, within its native 8,192-piece limit. Publication details are provided in the [bibliography](app/publications.json); the source PDFs and full extracted articles are not redistributed here. See the [model descriptions](models/README.md) for configurations, results and limitations.

## Supporting Files and Scripts

| Folder or file | Use |
| --- | --- |
| [app/](app/) | Browser interface, Python server and model calculations |
| [Dockerfile](Dockerfile) and [scripts/](scripts/) | Runtime asset preparation, Docker build, testing and image publication |
| [workshop/](workshop/README.md) | Printable and interactive teaching materials, with document-generation scripts |
| [reproducibility/tiny-story-model/](reproducibility/tiny-story-model/README.md) | TinyStories preparation, tokenizer, training and evaluation |
| [reproducibility/uveitis-adaptation/](reproducibility/uveitis-adaptation/README.md) | Publication text preparation, LoRA fine-tuning and checkpoint selection |
| [evaluation/](evaluation/README.md) | Questionnaire analysis with synthetic example data; participant responses are not included |
| [tests/](tests/) | Application, asset and numerical checks |

## Documentation

- [Install, run and troubleshoot the application](docs/installation.md)
- [Host a workshop on AWS EC2](docs/aws-deployment.md)
- [Use previously downloaded models offline](docs/offline-use.md)
- [Build and test the Docker image](docs/docker-build.md)
- [Understand the models and calculations](docs/architecture.md)
- [Reproduce data preparation and model training](reproducibility/README.md)
- [Prepare and deliver a workshop](workshop/README.md)

## How to Cite?

The accompanying manuscript is:

Nagarajan V, Jittayasothorn Y, Caspi RR. *Transformer-in-Paper and The Next Word Lab: An Open Hands-On Resource for Language-Model Literacy.*

Software citation metadata are provided in [CITATION.cff](CITATION.cff).

The visual flow in the final Learning lab step was inspired by **Transformer Explainer** (Cho et al., 2025), DOI: [10.1609/aaai.v39i28.35347](https://doi.org/10.1609/aaai.v39i28.35347). We also acknowledge the TinyStories and SmolLM2 projects; source and license details are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

Our contributions are released under [CC0](LICENSE). Third-party text, models and software retain their original licenses, including CDLA-Sharing-1.0 for TinyStories text and Apache-2.0 for SmolLM2. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
