"""Verify local base bytes against the historical pinned-base manifest."""
from pathlib import Path
import hashlib,json

def digest(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
 return h.hexdigest()

def verify_base(directory):
 manifest=json.loads((Path(__file__).resolve().parents[1]/'historical/base-manifest.json').read_text())
 for row in manifest['files']:
  path=Path(directory)/Path(row['path']).name
  if not path.is_file() or digest(path)!=row['sha256']:raise ValueError('Pinned base file missing or different: '+str(path))
 return manifest
