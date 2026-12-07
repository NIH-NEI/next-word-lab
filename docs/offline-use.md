# Use downloaded models offline

The tiny model and uveitis adapter are included in the Docker image. To use the Larger model lab offline, download the original SmolLM2 base once and retain the same Docker data volume.

## 1. Prepare while connected to the internet

```bash
docker pull --platform linux/amd64 tebuffer/next-word-lab:1.0.0
docker run --rm --platform linux/amd64 -v next-word-lab-data:/data tebuffer/next-word-lab:1.0.0 --download-base
```

Wait for `Pinned SmolLM2 base is cached and verified. Offline use is ready.` Do not run a larger-model request during this preparation.

## 2. Verify the cache without a network connection

```bash
docker volume inspect next-word-lab-data
docker run --rm --pull=never --platform linux/amd64 --network none -v next-word-lab-data:/data -e NEXT_WORD_ALLOW_MODEL_DOWNLOAD=0 -e HF_HUB_OFFLINE=1 tebuffer/next-word-lab:1.0.0 --download-base
```

Here `--download-base` checks the existing files: downloads are disabled, and this temporary container has no network connection. If the image, volume or cache is missing, complete step 1 before proceeding.

## 3. Start the app with downloads disabled

If `next-word-lab-container` already exists, finish active fine-tuning, then remove only that container:

```bash
docker stop next-word-lab-container
docker rm next-word-lab-container
```

The named volume and saved models remain. Skip those two commands if there is no previous container. Start the app with:

```bash
docker run -d --name next-word-lab-container --platform linux/amd64 --pull=never --restart unless-stopped -p 127.0.0.1:8765:8080 -v next-word-lab-data:/data -e NEXT_WORD_ALLOW_MODEL_DOWNLOAD=0 -e HF_HUB_OFFLINE=1 tebuffer/next-word-lab:1.0.0
```

Open **http://127.0.0.1:8765/**.

| Setting | Purpose |
| --- | --- |
| `--pull=never` | Use the image already downloaded to this computer |
| `-v next-word-lab-data:/data` | Reuse the downloaded base and saved tiny-model fine-tunes |
| `NEXT_WORD_ALLOW_MODEL_DOWNLOAD=0` | Disable the app's automatic base-model download |
| `HF_HUB_OFFLINE=1` | Use local files without Hugging Face Hub requests |

The app retains Docker networking so the browser can reach it. These settings prevent model downloads; they are not a general network firewall. Use `--network none` only for the temporary verification container above.

## 4. Stop and reuse the same container

```bash
docker stop next-word-lab-container
docker start next-word-lab-container
```

The container retains its settings. `docker start` cannot change an older container's environment; recreate it once using step 3 to enable download-disabled operation. Moving to another computer requires transferring both the image and populated data volume.

See the [installation guide](installation.md) for storage locations and troubleshooting.
