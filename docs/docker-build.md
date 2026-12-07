# Build and test the Docker image

The Dockerfile builds the same shared-workspace application used in the workshop. It includes the application, tiny-model checkpoints, teaching files and uveitis adapter. The original SmolLM2 base downloads separately when first needed.

## Requirements

Install Docker with Linux/AMD64 support and Python 3.11 or later for the preparation scripts. Node.js is optional for JavaScript syntax checks. Run the commands below from the repository root.

To use the application without building it, follow the [installation guide](installation.md).

## 1. Prepare the model files

```bash
python3 scripts/prepare_runtime.py
python3 scripts/validate_source.py --runtime
```

The preparation script copies the required files from the published image identified in [data/runtime-assets.json](../data/runtime-assets.json). It uses a temporary stopped container, checks every file's size and SHA-256, then removes that container. It does not start the application or download the SmolLM2 base.

Use `python3 scripts/prepare_runtime.py --offline` if that image is already cached. To check files already prepared without Docker or internet access, use `python3 scripts/prepare_runtime.py --verify-only`.

The large files are placed in `runtime/tiny/` and `runtime/uveitis-adapter/`, outside Git tracking. Keep the Dockerfile's explicit `COPY` paths and the `.dockerignore` allowlist: they include only application files and required assets, excluding publication texts and workshop/research documents. Our contributions are CC0; teaching text and third-party software retain their licences.

## 2. Build the image

```bash
python3 scripts/build_image.py --tag next-word-lab:local --version local
```

The helper verifies the runtime files and records the source fingerprint, built image ID and installed packages in `reports/`. These identify exactly what was tested.

For a manual build after preparing the runtime:

```bash
docker build --platform linux/amd64 --build-arg APP_VERSION=local -t next-word-lab:local .
```

Use the build helper if you plan to publish: the manual command does not create the build record required by the publication checks.

The image provides Python and CPU PyTorch. Compare the generated `reports/requirements-linux-built.txt` with [requirements-linux-tested.txt](../requirements-linux-tested.txt) to inspect installed dependencies. Some utility/transitive dependencies allow compatible versions, so a rebuild need not have identical package bytes. To run the exact published image, use its immutable digest:

```bash
docker pull --platform linux/amd64 tebuffer/next-word-lab@sha256:d6276a77ffc692e055aa19a64e1d7d667b20b051015274579a718f4e2e9763bb
```

## 3. Test the image

```bash
python3 tests/run_container_smoke.py --image next-word-lab:local
```

This test starts a temporary loopback container and disposable data volume. It checks health, tiny-model predictions, live tiny-model fine-tuning, model saving, restart/reload, deletion and publication-bibliography routes. It removes only its test container and volume. Larger-model calculations require the additional test below.

```bash
python3 tests/run_container_smoke.py --image next-word-lab:local --large
```

The full test also checks base/uveitis-adapted predictions and cached use with container networking disabled. A fresh base download needs internet access and approximately 728 MB for the model files.

To reuse an existing base directory without modifying it:

```bash
python3 tests/run_container_smoke.py --image next-word-lab:local --large --base-dir /absolute/path/to/smollm2-360m-base
```

The directory is mounted read-only. The test report records whether the base was supplied locally or downloaded. These functional tests do not measure concurrent-user capacity. The app uses shared saved-model storage and processes larger-model requests one at a time.

## 4. Publish a tested image

Authenticate to Docker Hub privately:

```bash
docker login --username YOUR_DOCKERHUB_USERNAME
```

Choose a new explicit version, build it, then run the full test before publishing. For example:

```bash
python3 scripts/build_image.py --tag next-word-lab:local --version 1.0.1
python3 tests/run_container_smoke.py --image next-word-lab:local --large
python3 scripts/publish_image.py --image next-word-lab:local --tag tebuffer/next-word-lab:1.0.1 --publish
```

The publish script requires a passing full test for the exact current source and local image ID. It will not overwrite the published `1.0.0` tag or another versioned image with different contents. It verifies the registry digest against the tested image configuration. Keep credentials out of source files and image layers.

## 5. Create a source archive

```bash
python3 scripts/package_source.py --output build/next-word-lab-source.zip
python3 scripts/package_source.py --output build/next-word-lab-build.zip --include-runtime
```

The first archive includes source files; the second also includes the runtime files after manifest verification. Both include a per-file SHA-256 inventory.

Packaging uses Git-tracked/staged files, not a recursive scan of the project folder. It rejects an empty Git index, unstaged changes, unexpected binary model files and sensitive/generated paths. Review and stage the intended contents before packaging; the script does not stage or commit anything. Publication PDFs/full texts, upstream base weights, user-created fine-tunes and credentials are excluded from the source package.
