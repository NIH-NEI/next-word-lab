"""Recover the original 256-record reference from a user-supplied snapshot.

No network calls. Input JSONL needs id/title/text fields. Keeps original file
order, selects historical article IDs and takes the first2,000 characters.
Requires each selected text hash to match; never silently substitutes live text.
The original reference text is not distributed in this repository.
"""
import argparse,json,hashlib
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input-jsonl',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
a.output=a.output.expanduser().resolve();repository=Path(__file__).resolve().parents[3]
if a.output==repository or repository in a.output.parents:p.error('--output must be outside the source checkout.')
expected=json.loads((Path(__file__).resolve().parents[1]/'historical/reference-identifiers.json').read_text());wanted={str(r['id']):r for r in expected};rows=[]
with a.input_jsonl.open() as source:
 for line in source:
  r=json.loads(line)
  if str(r['id']) in wanted:
   text=r['text'][:2000]
   if hashlib.sha256(text.encode()).hexdigest()!=wanted[str(r['id'])]['text_sha256']:raise ValueError('Snapshot text differs: '+str(r['id']))
   rows.append({'id':r['id'],'title':r['title'],'text':text})
if len(rows)!=len(expected):raise ValueError('Need all256 original reference IDs exactly once.')
payload=(json.dumps(rows,indent=2)+'\n').encode()
expected_hash=json.loads((Path(__file__).resolve().parents[1]/'historical/optional-input-hashes.json').read_text())['general_reference_sha256']
if hashlib.sha256(payload).hexdigest()!=expected_hash:raise ValueError('Record order/title/encoding differs from the original reference; not certified identical.')
if a.output.exists():raise ValueError('Refusing to overwrite an existing reference output.')
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(payload)
print('PASS: original general-text reference reconstructed and SHA-256 verified.')
