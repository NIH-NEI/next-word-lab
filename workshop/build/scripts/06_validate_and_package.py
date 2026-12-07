"""Validate and package the offline teaching release; never trains/starts an app.

python3 workshop/build/scripts/06_validate_and_package.py
python3 workshop/build/scripts/06_validate_and_package.py --verify-only

Checks local document/anchor links, exact supplied story identity, representative
training arithmetic, PDF page geometry/counts, JSON readability and Python/JS
syntax. Actual browser layout and educational outcomes are not measured here.
The SHA manifest excludes itself and the final ZIP (self-reference) and excludes
QA previews and the separate research-source archive. --verify-only is read-only.
"""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import argparse
import ast
import hashlib
import json
import math
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pypdf import PdfReader

from build_paths import SOURCE, OUTPUT as ROOT
MANIFEST=SOURCE/'content/teaching-file-manifest.json'
ARCHIVE=ROOT/'transformer-in-paper-instructor-kit-v2.0.zip'
EXCLUDE={'qa','__pycache__','.venv','.git'}
EXPECTED={
 'instructor-guide.pdf':15,
 'participant/participant-pack.pdf':13,
 'participant/cards-1-to-5.pdf':5,
 'participant/starting-story.pdf':2,
 'instructor-keys/completed-cards.pdf':5,
 'instructor-keys/second-example.pdf':1,
 'planning/90-minute-agenda.pdf':1,
 'planning/preparation-checklist.pdf':2,
 'planning/printing-and-packing.pdf':1,
 'planning/troubleshooting.pdf':2,
 'handouts/numbers-and-bridge.pdf':2,
 'handouts/generation-and-seeds.pdf':1,
 'handouts/scientific-checks.pdf':2,
 'handouts/take-home.pdf':1,
 'handouts/glossary.pdf':2,
 **{'participant/card-'+str(i)+'.pdf':1 for i in range(1,6)}
}


def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
 return h.hexdigest()


def distributed():
 return sorted(p for p in ROOT.rglob('*') if p.is_file()
   and not any(part in EXCLUDE for part in p.relative_to(ROOT).parts)
   and p!=ARCHIVE and p!=MANIFEST
   and p!=ROOT/'publication/pre-revision-source-snapshot.zip'
   and p.suffix!='.pyc')


class Document(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True);self.ids=set();self.links=[];self.scripts=[];self.active=False
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.add(a['id'])
  for k in ['href','src']:
   if k in a:self.links.append(a[k])
  if tag=='script':
   self.active=a.get('type','') not in ['application/json','application/ld+json'] and 'src' not in a
   if self.active:self.scripts.append('')
 def handle_data(self,data):
  if self.active:self.scripts[-1]+=data
 def handle_endtag(self,tag):
  if tag=='script':self.active=False


def close(actual,expected,tol=1e-10):
 assert len(actual)==len(expected)
 assert all(abs(a-b)<tol for a,b in zip(actual,expected)),(actual,expected)


def validate():
 allowed={'assets','participant','instructor-keys','planning','handouts','tools','references'}
 for p in ROOT.iterdir():
  assert (p.name in allowed if p.is_dir() else p.name in {'index.html','guide.html','instructor-guide.pdf','README.txt',ARCHIVE.name}), 'Non-teaching item in instructor folder: '+p.name
 for p in (SOURCE/'scripts').glob('*.py'):ast.parse(p.read_text(),filename=str(p))
 pdfs=[]
 for path in sorted(ROOT.rglob('*.pdf')):
  if any(p in EXCLUDE for p in path.relative_to(ROOT).parts):continue
  rel=path.relative_to(ROOT).as_posix();reader=PdfReader(path)
  assert rel in EXPECTED,'Uncatalogued PDF '+rel
  assert len(reader.pages)==EXPECTED[rel],(rel,len(reader.pages))
  for p in reader.pages:
   assert 580<float(p.mediabox.width)<610 and 830<float(p.mediabox.height)<850,rel
   text=(p.extract_text() or '').strip()
   assert text,rel+' has empty page'
   for phrase in ['post-pilot','manuscript','outcome evaluation','formal questionnaire','publication archive']:
    assert phrase not in text.casefold(),(rel,phrase)
  pdfs.append(dict(path=rel,pages=len(reader.pages)))
 assert len(pdfs)==20, len(pdfs)
 docs={}
 for path in ROOT.rglob('*.html'):
  if any(p in EXCLUDE for p in path.relative_to(ROOT).parts):continue
  d=Document();d.feed(path.read_text());docs[path.resolve()]=d
 links=0;missing=[]
 for path,doc in docs.items():
  for link in doc.links:
   u=urlsplit(link)
   if u.scheme or u.netloc or not link:continue
   target=(path.parent/unquote(u.path)).resolve() if u.path else path
   links+=1
   if target in (ARCHIVE,MANIFEST):continue # created immediately after validation
   if not target.is_file():missing.append((str(path.relative_to(ROOT)),link))
   elif u.fragment and target in docs and u.fragment not in docs[target].ids:
    missing.append((str(path.relative_to(ROOT)),link+' [missing anchor]'))
 assert not missing,missing
 story=(SOURCE/'content/source-story.txt').read_bytes()
 assert (ROOT/'participant/starting-story.txt').read_bytes()==story
 cards=json.loads((SOURCE/'content/card-answers.json').read_text())
 first=cards['first_example'];h=.04*1+.18*2+.78*3
 assert abs(h-2.74)<1e-12
 close(first['matching_scores'],[1.5,3,4.5]);close(first['candidate_logits'],[.548,1.37,-.274])
 after=[old+.1*h*(target-p) for old,target,p in zip([.2,.5,-.1],[1,0,0],[.27,.61,.12])]
 close(after,[.40002,.33286,-.13288])
 logits=[h*w for w in after];ex=[math.exp(z-max(logits)) for z in logits];p=[v/sum(ex) for v in ex]
 second=[w+.1*h*(t-prob) for w,t,prob in zip(after,[0,1,0],p)]
 close(second,[.26727596408385756,.4964275157533118,-.16370347983716935])
 sampling=json.loads((SOURCE/'content/sampling-reference.json').read_text())
 assert [f['picked'] for f in sampling['fixtures']]==['little','little','little','store']
 for path in distributed():
  if path.suffix=='.json':json.loads(path.read_text())
  elif path.suffix=='.py':ast.parse(path.read_text(),filename=str(path))
 node=shutil.which('node')
 if not node:raise RuntimeError('Install Node.js and put node on PATH to run the documented JavaScript checks.')
 js_count=0;interaction_reports=[]
 if node:
  with tempfile.TemporaryDirectory(prefix='paper-guide-js-') as folder:
   for path,doc in docs.items():
    for script in doc.scripts:
     file=Path(folder)/('script-'+str(js_count)+'.js');file.write_text(script)
     result=subprocess.run([node,'--check',str(file)],capture_output=True,text=True)
     assert result.returncode==0,(str(path.relative_to(ROOT)),result.stderr)
     js_count+=1
  for test in sorted((SOURCE/'scripts/tests').glob('test_*.cjs')):
   result=subprocess.run([node,str(test)],capture_output=True,text=True,cwd=ROOT)
   assert result.returncode==0,(test.name,result.stdout,result.stderr)
   interaction_reports.append(dict(test=test.relative_to(SOURCE).as_posix(),status='PASS',output=result.stdout.strip()))
 return dict(status='PASS',scope='Static release/numerical validation; PDF visual review remains separate; public portability verification records describe the rendered comparison.',
  pdfs=pdfs,pdf_files=len(pdfs),pdf_pages_including_packets=sum(p['pages'] for p in pdfs),html_files=len(docs),local_links_checked=links,
  javascript_scripts_syntax_checked=js_count,node_available=bool(node),interaction_tests=interaction_reports,story_bytes_identical=True,first_and_second_weight_updates_checked=True,
  python=platform.python_version(),limitations=['No participant outcome evaluation of this revision.', 'No target deployment capacity test.', 'No claim of visual browser testing from static/DOM tests.'])


def verify():
 record=json.loads((MANIFEST).read_text())
 bad=[]
 for row in record['files']:
  p=ROOT/row['path']
  if not p.is_file() or p.stat().st_size!=row['bytes'] or sha(p)!=row['sha256']:bad.append(row['path'])
 assert not bad,'Manifest mismatch: '+str(bad)
 print('PASS: '+str(len(record['files']))+' distributed teaching-file hashes match.')


def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--verify-only',action='store_true');args=parser.parse_args()
 if args.verify_only:verify();return
 report=validate()
 (SOURCE/'content/release-validation.json').write_text(json.dumps(report,indent=2)+'\n')
 files=distributed()
 record=dict(version='2.0.0',date='2026-11-19',algorithm='SHA-256',scope='Distributed teaching files; excludes manifest itself, final ZIP, QA previews and separate original-source ZIP.',files=[dict(path=p.relative_to(ROOT).as_posix(),bytes=p.stat().st_size,sha256=sha(p)) for p in files])
 (MANIFEST).write_text(json.dumps(record,indent=2)+'\n')
 with zipfile.ZipFile(ARCHIVE,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in files:
   z.write(p,'instructor-guide/'+p.relative_to(ROOT).as_posix())
 verify()
 print('PASS: '+str(report['pdf_files'])+' PDFs; '+str(report['html_files'])+' HTML files; '+str(report['local_links_checked'])+' local links. Created '+ARCHIVE.name+' ('+str(round(ARCHIVE.stat().st_size/1024/1024,1))+' MiB).')


if __name__=='__main__':main()
