"""Obtain the pinned upstream base once; keep it in the user's data volume.

Our image contains the trained tiny model and uveitis adapter. The upstream
SmolLM2 base is downloaded directly from Hugging Face when first needed.
"""
from pathlib import Path
import hashlib
import json
import os

REPO='HuggingFaceTB/SmolLM2-360M'
REVISION='f8027fd0eaeea54caa13c31d31b9fdc459c38b49'
MANIFEST=Path(__file__).with_name('base-model-manifest.json')


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()


def ensure_base(destination):
    destination=Path(destination)
    expected=json.loads(MANIFEST.read_text())['files']
    present=all((destination/r['name']).is_file() and (destination/r['name']).stat().st_size==r['bytes'] for r in expected)
    if not present:
        if os.environ.get('NEXT_WORD_ALLOW_MODEL_DOWNLOAD','1')!='1' or os.environ.get('HF_HUB_OFFLINE','0').casefold() in ['1','true','yes','on']:
            raise ValueError('The cached SmolLM2 base is missing. Allow internet access once and run this image with --download-base to prepare it for offline use.')
        from huggingface_hub import snapshot_download
        destination.mkdir(parents=True,exist_ok=True)
        snapshot_download(repo_id=REPO,revision=REVISION,local_dir=str(destination),
            allow_patterns=[r['name'] for r in expected]+['README.md','LICENSE*','NOTICE*'])
    for row in expected:
        p=destination/row['name']
        if not p.is_file() or sha(p)!=row['sha256']:
            raise ValueError('SmolLM2 base verification failed for '+row['name']+'. Restore the pinned base files before retrying.')
    return destination
