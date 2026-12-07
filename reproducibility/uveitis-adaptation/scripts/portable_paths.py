"""Explicit paths for local, user-supplied corpora; imports no model libraries."""
from pathlib import Path
import argparse

def arguments(description,source=False,training=False):
 p=argparse.ArgumentParser(description=description)
 p.add_argument('--work-dir',required=True,type=Path,help='Private local working directory for source PDFs, extracted text and generated artifacts; not committed to Git.')
 if source:p.add_argument('--source-dir',required=True,type=Path,help='Folder containing the 14 explicitly named PDFs obtained by the user.')
 if training:
  p.add_argument('--base-model-dir',required=True,type=Path,help='Local pinned original SmolLM2-360M directory; no model downloads occur here.')
  p.add_argument('--device',choices=['cpu','mps','cuda'],default='cpu')
  p.add_argument('--reference-json',type=Path,help='Optional local general-text reference records [{"text":...}]. Omitted reference evaluation is explicitly recorded.')
  p.add_argument('--prompts-json',type=Path,help='Optional local completion prompts [{"prompt":...}]. Original prompt text is not redistributed.')
 a=p.parse_args();a.work_dir=a.work_dir.expanduser().resolve()
 repository=Path(__file__).resolve().parents[3]
 if a.work_dir==repository or repository in a.work_dir.parents:p.error('--work-dir must be outside the source checkout to keep PDFs and article text out of Git.')
 return a
