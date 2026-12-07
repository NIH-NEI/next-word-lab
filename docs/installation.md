# Install and use The Next Word Lab

The Docker image provides the shared-workspace application used in the workshop, its CPU dependencies, the tiny story model, training checkpoints, teaching data and the selected Pass-6 uveitis adapter. No API key or paid model service is required.

The original SmolLM2-360M base downloads once when needed. Publication PDFs/full texts and research questionnaires are not part of the image. Users supply text for their own tiny-model fine-tuning.

## 1. Install Docker

Install [Docker Desktop](https://docs.docker.com/get-docker/) on macOS/Windows or Docker Engine on Linux. Start Docker, open a terminal and check:

```bash
docker version
```

Use Linux-container mode. On Linux, add `sudo` before Docker commands if your installation requires it. The image targets **Linux/AMD64**; Apple Silicon uses Docker's AMD64 emulation, which can be slower.

A practical starting allocation for a local demonstration is **4 CPU cores, 8 GB RAM available to Docker and 10 GB free disk space**. These are setup recommendations, not a measured concurrent-user capacity. Allow extra resources for other workloads.

## 2. Download and start the app

```bash
docker pull --platform linux/amd64 tebuffer/next-word-lab:1.0.0
docker run -d --name next-word-lab-container --platform linux/amd64 --restart unless-stopped -p 127.0.0.1:8765:8080 -v next-word-lab-data:/data tebuffer/next-word-lab:1.0.0
```

Open **http://127.0.0.1:8765/**. The tiny-model Learning lab is ready to use. There is no separate model folder to create or mount: Docker creates the named data volume, `next-word-lab-data`.

To download the exact published image by its immutable identifier, use:

```bash
docker pull --platform linux/amd64 tebuffer/next-word-lab@sha256:d6276a77ffc692e055aa19a64e1d7d667b20b051015274579a718f4e2e9763bb
```

## 3. Prepare the larger model before a workshop

The first Larger model lab calculation requires about **728 MB** of base-model files and may take several minutes to download. Prepare these before the session:

```bash
docker run --rm --platform linux/amd64 -v next-word-lab-data:/data tebuffer/next-word-lab:1.0.0 --download-base
```

Wait for `Pinned SmolLM2 base is cached and verified. Offline use is ready.` Do not run a larger-model request during preparation. The app's health check can be ready before this download is complete.

The download comes from [HuggingFaceTB/SmolLM2-360M](https://huggingface.co/HuggingFaceTB/SmolLM2-360M), revision `f8027fd0eaeea54caa13c31d31b9fdc459c38b49`. Files are checked against [base-model-manifest.json](../app/base-model-manifest.json).

### Reuse the downloaded model with downloads disabled

Keep the same populated `next-word-lab-data` volume. Verify it without network access:

```bash
docker volume inspect next-word-lab-data
docker run --rm --pull=never --platform linux/amd64 --network none -v next-word-lab-data:/data -e NEXT_WORD_ALLOW_MODEL_DOWNLOAD=0 -e HF_HUB_OFFLINE=1 tebuffer/next-word-lab:1.0.0 --download-base
```

Here `--download-base` checks existing files; it cannot download them. Resolve a missing image, volume or incomplete cache before proceeding.

If the app container already exists, finish active fine-tuning and replace only that container:

```bash
docker stop next-word-lab-container
docker rm next-word-lab-container
```

Those commands retain the data volume. Skip them if there is no previous container, then start with:

```bash
docker run -d --name next-word-lab-container --platform linux/amd64 --pull=never --restart unless-stopped -p 127.0.0.1:8765:8080 -v next-word-lab-data:/data -e NEXT_WORD_ALLOW_MODEL_DOWNLOAD=0 -e HF_HUB_OFFLINE=1 tebuffer/next-word-lab:1.0.0
```

Open **http://127.0.0.1:8765/**. `--pull=never` prevents image downloads; the two environment settings prevent automatic model downloads and Hugging Face Hub requests. They are not a general network firewall. The browser app retains Docker networking; use `--network none` only for the temporary cache check. See the [offline-use guide](offline-use.md) for later restarts and moving to another computer.

## 4. Work through the labs

1. **Learning lab:** inspect the story, text pieces, starting numbers, practice predictions, training checkpoints, saved patterns and generated text.
2. **Fine-tune lab:** paste/upload text, adapt a separate tiny-model copy, then compare sentence completions with the original. Saved models can be reloaded or deleted.
3. **Larger model lab:** compare the tiny story model, original SmolLM2-360M base and uveitis-adapted version using the same sentence beginning.
4. **Bigger picture, Glossary and References:** explore scale, terminology and sources.

The [instructor guide](../workshop/instructor-guide/index.html) connects the labs to the paper activity. Fluent specialist wording and reduced prediction error do not establish factual accuracy.

## 5. Saved files

| Container location | Contents | Storage |
| --- | --- | --- |
| `/opt/next-word/app/model/` | Tiny model, checkpoints, tokenizer and teaching data | Docker image |
| `/opt/next-word/uveitis-adapter/` | Selected uveitis LoRA adapter | Docker image |
| `/opt/next-word/licences/` | Licence texts and attribution notices | Docker image |
| `/data/smollm2-360m-base/` | Downloaded original base | `next-word-lab-data` volume |
| `/data/fine-tuned/` | User-created tiny fine-tunes, source text and training records | Same volume |

Stopping or replacing a container does not delete its named volume. Reuse `-v next-word-lab-data:/data` to retain the downloaded base and saved models. Deleting that volume erases its contents. Fine-tuning saves the uploaded source text there; handle unpublished or sensitive material according to your institution's policies.

## 6. Stop, restart and check the app

```bash
docker stop next-word-lab-container
docker start next-word-lab-container
docker logs --tail 80 next-word-lab-container
curl --fail http://127.0.0.1:8765/healthz
```

The health response includes `"status":"ok"` and `"mode":"shared-instructor-workspace"`. Restarting the same container retains its download settings and data volume. To inspect larger-model loading errors:

```bash
docker exec next-word-lab-container tail -n 80 /tmp/next-word-smollm-worker.log
```

To recreate a container, stop and remove it, then repeat the appropriate `docker run` command above. To change versions, pull the chosen explicit tag and use it in that command. Check the new version's cache requirements before running offline. `docker start` does not change an existing container's environment settings.

## 7. Common issues

| Issue | What to check |
| --- | --- |
| Docker cannot connect | Start Docker Desktop or the Docker daemon |
| Container name already exists | Use `docker start next-word-lab-container`, or stop/remove it before recreating |
| Port 8765 is occupied | Use `-p 127.0.0.1:8766:8080` and open port 8766 |
| First larger-model request is slow | Prepare the base using `--download-base` |
| Download or hash verification fails | Check logs, internet access and free disk space, then retry; no Hugging Face token is normally needed |
| Process exits under load | Check Docker logs and memory allocation; avoid simultaneous fine-tuning and other heavy work |
| Another computer cannot connect | The command binds to localhost; shared hosting requires a host/proxy configuration |

The app uses a **shared instructor workspace**. Saved fine-tunes are shared, and larger-model requests are processed one at a time. It does not provide participant accounts or isolated sessions. Follow the [AWS EC2 deployment guide](aws-deployment.md) to host the workshop on Ubuntu with Nginx password authentication. It includes the public URL, `ALLOWED_ORIGINS`, firewall rules and instance restart procedure.

## 8. Licences and sources

Our application, teaching-model contributions, adapter contributions and documentation are provided under **CC0 1.0 Universal**. Third-party licences remain in force:

- **TinyStories teaching text:** [Ronen Eldan and Yuanzhi Li, TinyStories](https://huggingface.co/datasets/roneneldan/TinyStories), **CDLA-Sharing-1.0**. The bounded sample was trimmed to complete stories, deduplicated and divided into training, validation and test sets. Attribution and modification details accompany the data.
- **SmolLM2-360M base:** Hugging Face, **Apache-2.0**, downloaded from the pinned revision with upstream notices.
- **Uveitis publications:** bibliographic details only; original PDFs/full texts are not redistributed.
- **Dependencies:** their respective licences and installed notices apply.
- Visual flow inspired by **Transformer Explainer (Cho et al., 2025)**, DOI: [10.1609/aaai.v39i28.35347](https://doi.org/10.1609/aaai.v39i28.35347).

See [third-party notices](../THIRD_PARTY_NOTICES.md) and [model descriptions](../models/README.md). Model files download from Hugging Face; model calculations run on the computer hosting this container.
