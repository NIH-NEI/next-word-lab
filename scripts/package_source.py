#!/usr/bin/env python3
"""Package reviewed Git-tracked source, optionally with verified runtime assets.

Examples (from a reviewed/staged or committed checkout):
  python3 scripts/package_source.py --output build/next-word-lab-source.zip
  python3 scripts/package_source.py --output build/next-word-lab-build.zip --include-runtime

The Git index is the publication allowlist. Untracked and ignored local data are
never added by a recursive directory scan. An empty index fails deliberately;
review and stage the intended public files first. Runtime assets are included
only with --include-runtime and only after exact manifest verification. No Git
staging/commit, model training, Docker build or registry upload occurs here.
"""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import zipfile
from prepare_runtime import ROOT,read_manifest,verify


def collect_files(root,include_runtime=False):
    root=Path(root).resolve()
    result=subprocess.run(['git','-C',str(root),'ls-files','--cached','-z'],capture_output=True)
    if result.returncode:raise ValueError('Source packaging requires a Git checkout with reviewed tracked files.')
    names=sorted(set(name.decode('utf-8') for name in result.stdout.split(b'\0') if name))
    if not names:raise ValueError('No tracked files in the Git index. Review and stage the intended public source before packaging; untracked local drafts are not a publication allowlist.')
    changed=subprocess.run(['git','-C',str(root),'diff','--quiet','--'],capture_output=True)
    if changed.returncode:raise ValueError('Tracked source has unstaged changes. Review and stage the intended file contents before packaging.')
    files=[]
    for name in names:
        rel=Path(name);path=root/rel
        if rel.is_absolute() or '..' in rel.parts:raise ValueError('Unsafe tracked path: '+name)
        if path.is_symlink():raise ValueError('Refusing tracked source symlink: '+name)
        if not path.is_file():raise ValueError('Tracked source file missing/not regular: '+name)
        if rel.parts[0]=='runtime' and name!='runtime/README.md':raise ValueError('Heavy runtime must stay outside Git tracking; use --include-runtime for verified assets: '+name)
        if any(part in {'.git','.venv','venv','__pycache__','node_modules','reports','build','.pytest_cache'} for part in rel.parts):raise ValueError('Generated/private directory was tracked unexpectedly: '+name)
        if path.suffix in {'.pyc','.zip','.pt','.safetensors','.npy','.pem','.key'} or path.name in {'.env','.DS_Store','model.safetensors','uveitis-corpus.txt','all-publications.txt','paragraph_ledger.json'}:raise ValueError('Unexpected sensitive/generated tracked file: '+name)
        files.append(path)
    if include_runtime:
        manifest=read_manifest(root/'data/runtime-assets.json');verify(root/'runtime',manifest)
        files += [root/'runtime'/row['path'] for row in manifest['files']]
    return sorted(set(files))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--include-runtime',action='store_true')
    args=parser.parse_args()
    if args.output.suffix.lower()!='.zip':parser.error('--output must name a ZIP file.')
    try:files=collect_files(ROOT,args.include_runtime)
    except (ValueError,OSError) as error:parser.exit(1,str(error)+'\n')
    if args.output.resolve() in files:parser.error('Refusing to replace a tracked source file with the archive.')
    manifest=[dict(path=f.relative_to(ROOT).as_posix(),bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in files]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.output,'w',zipfile.ZIP_DEFLATED) as archive:
        for path in files:archive.write(path,'next-word-lab/'+path.relative_to(ROOT).as_posix())
        archive.writestr('next-word-lab/package-manifest.json',json.dumps({'source_selection':'Reviewed Git-tracked files only','runtime_included':args.include_runtime,'files':manifest},indent=2)+'\n')
    print(f'PASS: packaged {len(files)} files; runtime included={args.include_runtime}.')


if __name__=='__main__':main()
