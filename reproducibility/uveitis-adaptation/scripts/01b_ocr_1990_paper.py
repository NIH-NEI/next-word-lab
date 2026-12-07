#!/usr/bin/env python3
"""Recover unusably spaced text from1990 PDF using real page images, not an LLM.
Example: python scripts/01b_ocr_1990_paper.py
Poppler200dpi renders pages2..7 (page1 is a publisher cover); Tesseract eng/psm3
recognizes layout. Original extraction and OCR are both preserved. OCR can still
misread strains/symbols/numbers; prose filtering and sample review follow.
So what: 's u s c e p t i b i l i t y' must not become the model's training text.
"""
from pathlib import Path
from portable_paths import arguments
a=arguments(__doc__)
import subprocess,json
R=a.work_dir
if (R/'reports/training_provenance.json').exists():raise SystemExit('Prepared inputs are frozen after training starts; choose a new --work-dir.')
folder=R/'data/ocr';folder.mkdir(parents=True,exist_ok=True)
subprocess.run(['pdftoppm','-f','2','-l','7','-r','200','-png',str(R/'sources/P13.pdf'),str(folder/'P13')],check=True,stderr=subprocess.DEVNULL)
pages=[''];logs=[]
for p in sorted(folder.glob('P13-*.png')):
 out=subprocess.run(['tesseract',str(p),'stdout','-l','eng','--psm','3'],check=True,capture_output=True,text=True);pages.append(out.stdout);logs.append({'image':p.name,'stderr':out.stderr});print('OCR',p.name,flush=True)
(R/'data/raw/P13.ocr.txt').write_text('\f'.join(pages)+'\f');(folder/'ocr_log.json').write_text(json.dumps(logs,indent=2)+'\n')
