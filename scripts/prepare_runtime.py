#!/usr/bin/env python3
"""Prepare the exact teaching runtime without author-specific folders.

Examples (run from the repository root):
  python3 scripts/prepare_runtime.py
  python3 scripts/prepare_runtime.py --offline
  python3 scripts/prepare_runtime.py --verify-only
  python3 scripts/prepare_runtime.py --destination /path/to/local-runtime

The source image is pinned in data/runtime-assets.json. Docker creates a stopped
container, copies only two allowlisted runtime directories, verifies every size
and SHA-256, then removes that disposable container. The app is never executed;
the upstream SmolLM2 base is never downloaded by this operation. --offline fails
if the immutable image is not cached. --verify-only needs neither Docker nor a
network. Existing mismatched assets are never silently overwritten.
"""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import uuid

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'data/runtime-assets.json'


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()


def read_manifest(path=MANIFEST):
    data=json.loads(Path(path).read_text())
    paths=[row['path'] for row in data['files']]
    if len(paths)!=len(set(paths)):raise ValueError('Duplicate runtime manifest paths.')
    for name in paths:
        p=Path(name)
        if p.is_absolute() or '..' in p.parts or p.parts[0] not in ['tiny','uveitis-adapter']:
            raise ValueError('Unsafe runtime manifest path: '+name)
    return data


def verify(destination,manifest=None):
    manifest=manifest or read_manifest();destination=Path(destination)
    expected={r['path']:r for r in manifest['files']};errors=[]
    actual={p.relative_to(destination).as_posix() for folder in manifest['container_paths']
            for p in (destination/folder).rglob('*') if p.is_file() or p.is_symlink()}
    for name,row in expected.items():
        p=destination/name
        if not p.is_file() or p.is_symlink():errors.append('Missing/nonregular asset: '+name)
        elif p.stat().st_size!=row['bytes'] or sha(p)!=row['sha256']:errors.append('Size/SHA-256 mismatch: '+name)
    errors += ['Unexpected runtime file: '+name for name in sorted(actual-set(expected))]
    if errors:raise ValueError('\n'.join(errors))
    return len(expected)


def docker(*args,check=True):
    result=subprocess.run(['docker',*args],capture_output=True,text=True)
    if check and result.returncode:raise RuntimeError('Docker failed: '+result.stderr.strip())
    return result


def prepare(destination,offline=False):
    destination=Path(destination).expanduser().resolve();manifest=read_manifest()
    if all((destination/folder).is_dir() for folder in manifest['container_paths']):
        return verify(destination,manifest)
    for folder in manifest['container_paths']:
        if (destination/folder).exists():raise ValueError('Partial existing runtime; review or move it before retrying: '+str(destination/folder))
    if shutil.which('docker') is None:raise RuntimeError('Install/start Docker, or use --verify-only for assets prepared elsewhere.')
    image=manifest['source_image']
    if docker('image','inspect',image,check=False).returncode:
        if offline:raise RuntimeError('Pinned image is not cached and --offline forbids pulling it.')
        docker('pull','--platform',manifest['platform'],image)
    name='next-word-assets-'+uuid.uuid4().hex[:12];created=False
    destination.parent.mkdir(parents=True,exist_ok=True)
    try:
        docker('create','--name',name,'--platform',manifest['platform'],'--entrypoint','/bin/true',image);created=True
        with tempfile.TemporaryDirectory(prefix='next-word-assets-',dir=destination.parent) as temp:
            stage=Path(temp)
            for folder,source in manifest['container_paths'].items():
                (stage/folder).mkdir()
                docker('cp',name+':'+source+'/.',str(stage/folder))
            count=verify(stage,manifest)
            destination.mkdir(parents=True,exist_ok=True)
            for folder in manifest['container_paths']:shutil.move(str(stage/folder),str(destination/folder))
            return count
    finally:
        if created:docker('rm',name,check=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination',type=Path,default=ROOT/'runtime',help='Local output directory; default: runtime/ under this repository.')
    parser.add_argument('--verify-only',action='store_true',help='Only check existing files; no Docker calls, downloads or file replacement.')
    parser.add_argument('--offline',action='store_true',help='Do not pull a missing source image; require it in the local Docker cache.')
    args=parser.parse_args()
    try:count=verify(args.destination) if args.verify_only else prepare(args.destination,args.offline)
    except (ValueError,RuntimeError,OSError) as error:parser.exit(1,str(error)+'\n')
    print(f'PASS: {count} runtime files match recorded sizes and SHA-256 hashes.')


if __name__=='__main__':main()
