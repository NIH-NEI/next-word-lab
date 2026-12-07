"""Shared release checks. No credentials, author folders or historical PASS reuse."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_fingerprint(root=ROOT):
    """Hash every file that enters the image plus the expected runtime manifest.

Runtime tensor/text contents are separately checked against the manifest. Docs,
old release receipts, transient tests and timestamps cannot authorize a build.
"""
    paths=[root/name for name in ['Dockerfile','.dockerignore','entrypoint.py','requirements.txt','LICENSE','THIRD_PARTY_NOTICES.md','data/runtime-assets.json']]
    paths+=sorted(p for folder in ['app','licences'] for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc')
    records=[{'path':p.relative_to(root).as_posix(),'sha256':sha(p)} for p in paths]
    return hashlib.sha256(json.dumps(records,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def current_pass(report,image_id,fingerprint):
    """Historical receipts or a report for other source/image bytes never pass."""
    return (report.get('status')=='PASS' and report.get('image_id')==image_id
            and report.get('source_fingerprint')==fingerprint
            and report.get('large_model_tested') is True
            and report.get('upstream_base_verified') is True)
