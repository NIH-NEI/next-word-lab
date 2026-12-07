# syntax=docker/dockerfile:1
# Workshop application plus our trained tiny model/adapter and teaching files.
# The upstream SmolLM2 base is downloaded once to the user's persistent volume.
ARG PYTHON_IMAGE=python:3.14-slim@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604
FROM ${PYTHON_IMAGE}

ARG APP_VERSION=source-unreleased
LABEL org.opencontainers.image.title="The Next Word Lab" \
      org.opencontainers.image.description="Visual language-model lab with bundled teaching models; upstream base cached on first use." \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.licenses="CC0-1.0" \
      org.opencontainers.image.vendor="National Eye Institute, National Institutes of Health"

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    HF_HUB_OFFLINE=0 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_DISABLE_XET=1 TOKENIZERS_PARALLELISM=false \
    OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TORCH_THREADS=2 MODEL_DEVICE=cpu \
    HOST=0.0.0.0 PORT=8080 SAVED_MODELS_DIR=/data/fine-tuned \
    SMOLLM_BASE_DIR=/data/smollm2-360m-base \
    SMOLLM_ADAPTER_DIR=/opt/next-word/uveitis-adapter \
    NEXT_WORD_ALLOW_MODEL_DOWNLOAD=1 HF_HOME=/data/huggingface \
    WORKER_LOG=/tmp/next-word-smollm-worker.log

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/next-word
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.15.0 \
    && python -m pip install --no-cache-dir -r requirements.txt \
    && python -m pip check

# Explicit allowlist. No publication PDFs/full text or upstream base weights.
COPY app/index.html app/lab.js app/lab.css app/server.py app/our_model.py \
     app/smollm_bridge.py app/smollm_worker.py app/cloud_storage.py \
     app/publications.json app/base_assets.py app/base-model-manifest.json ./app/
COPY runtime/tiny ./app/model/
COPY runtime/uveitis-adapter ./uveitis-adapter/
COPY entrypoint.py ./
COPY LICENSE THIRD_PARTY_NOTICES.md ./licences/
COPY licences/ ./licences/
RUN useradd --create-home --uid 10001 lab \
    && mkdir -p /data/fine-tuned \
    && chown -R lab:lab /data \
    && chmod -R a+rX /opt/next-word
USER lab
WORKDIR /opt/next-word/app
EXPOSE 8080
HEALTHCHECK --start-period=90s --interval=30s --timeout=10s \
    CMD python -c "import json,urllib.request; d=json.load(urllib.request.urlopen('http://127.0.0.1:8080/healthz',timeout=8)); assert d['status']=='ok' and d['mode']=='shared-instructor-workspace'"
ENTRYPOINT ["python", "-B", "/opt/next-word/entrypoint.py"]
