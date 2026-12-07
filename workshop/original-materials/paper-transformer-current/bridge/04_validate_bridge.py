"""Validate HTML links/IDs and export default control values for JS tests.
Uses only the standard library. Numerical trace verification is in03_build_bridge.
"""
from pathlib import Path
from html.parser import HTMLParser
import json
R=Path(__file__).resolve().parent
class Inspect(HTMLParser):
 def __init__(self):super().__init__();self.ids=[];self.links=[];self.values={};self.select=None;self.selected=set();self.jump=[];self.count=[]
 def handle_starttag(self,t,a):
  d=dict(a)
  if 'id' in d:self.ids.append(d['id'])
  if t=='a':self.links.append(d.get('href',''))
  if t=='input' and 'id' in d:self.values[d['id']]=d.get('value','')
  if t=='select':self.select=d.get('id')
  if t=='option' and self.select:
   if self.select not in self.values or 'selected' in d:self.values[self.select]=d.get('value','')
  if 'data-jump' in d:self.jump.append(d['data-jump'])
  if 'data-count' in d:self.count.append(d['data-count'])
 def handle_endtag(self,t):
  if t=='select':self.select=None
p=Inspect();p.feed((R/'index.html').read_text())
assert len(p.ids)==len(set(p.ids))
for link in p.links:
 if link.startswith(('http:','https:','#')):continue
 assert (R/link).exists(),link
for j in p.jump:assert j in p.ids
(R/'dom-controls.json').write_text(json.dumps(dict(ids=p.ids,values=p.values,jump=p.jump,count=p.count),indent=2))
print('PASS:',len(p.ids),'unique IDs; links and navigation anchors resolve.')
