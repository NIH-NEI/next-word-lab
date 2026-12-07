#!/usr/bin/env python3
"""Inventory supplied PDFs; preserve originals and two extraction views.
Example: python scripts/01_inventory_pdfs.py
Source list is explicit, never scans unrelated Downloads files. SHA256 detects
byte-identical duplicates. Poppler default text attempts reading order; -layout
preserves columns for audit. Original page breaks retained in raw text. No OCR
or scientific rewriting. Manifest records pages, metadata, checksums and counts.
So what: every later paragraph can be traced to a real supplied source page.
"""
import hashlib,json,subprocess,shutil
from pathlib import Path
from portable_paths import arguments
a=arguments(__doc__,source=True);R=a.work_dir;R.mkdir(parents=True,exist_ok=True)
if (R/'reports/training_provenance.json').exists():raise SystemExit('Prepared inputs are frozen after training starts; choose a new --work-dir.')
NAMES=['1-s2.0-S0896841103001434-main.pdf','7g1103004805.pdf','2314.pdf','Experimental Autoimmune Uveoretinitis in the Rat and Mouse - Caspi - 2003 - Current Protocols in Immunology - Wiley Online Library.pdf','JCI0315155.pdf','IR_27_2-3_149.pdf','jlb0057.pdf','1-s2.0-S0165572802002035-main.pdf','TH1 AND TH2 RESPONSES IN PATHOGENESIS AND REGULATION OF EXPERIMENTAL AUTOIMMUNE UVEORETINITIS.pdf','GENETIC CONTROL OF SUSCEPTIBILITY IN CLINICAL AND EXPERIMENTAL UVEITIS.pdf','nihms-2011526.pdf','nihms520450.pdf','The mouse as a model of experimental autoimmune uveoretinitis  EAU .pdf','nihms139829.pdf']
expected={r['id']:r for r in json.loads((Path(__file__).resolve().parents[1]/'source-inventory.json').read_text())}
rows=[]
for i,name in enumerate(NAMES,1):
 key=f'P{i:02d}';src=a.source_dir/name
 if hashlib.sha256(src.read_bytes()).hexdigest()!=expected[key]['sha256']:raise ValueError('Source PDF differs from the recorded original: '+name)
 dest=R/'sources'/f'{key}.pdf';dest.parent.mkdir(exist_ok=True);shutil.copyfile(src,dest)
 raw=R/'data/raw'/f'{key}.txt';raw.parent.mkdir(parents=True,exist_ok=True);layout=raw.with_suffix('.layout.txt')
 subprocess.run(['pdftotext','-enc','UTF-8',str(dest),str(raw)],check=True);subprocess.run(['pdftotext','-layout','-enc','UTF-8',str(dest),str(layout)],check=True)
 info=subprocess.check_output(['pdfinfo',str(dest)],text=True);(raw.parent/f'{key}.pdfinfo.txt').write_text(info)
 text=raw.read_text();row={'id':key,'original_name':name,'source_path':str(src),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'bytes':dest.stat().st_size,'pages':len(text.split('\f'))-1,'extracted_characters':len(text)};rows.append(row)
 print(key,name,'pages',row['pages'],'sha256',row['sha256'],flush=True)
(R/'inventory.json').write_text(json.dumps(rows,indent=2)+'\n')
