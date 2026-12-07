"""Portable build paths; no author home directory or private-project fallback."""
from pathlib import Path
import os
SOURCE=Path(os.environ.get('WORKSHOP_SOURCE_DIR',str(Path(__file__).resolve().parents[1]))).resolve()
WORKSHOP=SOURCE.parent
OUTPUT=Path(os.environ.get('WORKSHOP_OUTPUT_DIR',str(WORKSHOP/'instructor-guide'))).resolve()
ORIGINAL=WORKSHOP/'original-materials'
for folder in ['assets','participant','instructor-keys','planning','handouts','tools','references']:
    (OUTPUT/folder).mkdir(parents=True,exist_ok=True)
