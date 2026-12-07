"""Build the self-contained interactive bridge from verified real recordings.
Run after extraction scripts. Standard library only. Original draft is retained.
"""
from pathlib import Path
import json,hashlib,math,re
R=Path(__file__).resolve().parent
tiny=json.loads((R/'tiny-recordings.json').read_text());large=json.loads((R/'larger-recordings.json').read_text())
assert tiny['width']==128 and large['width']==960
assert large['base_parameters']==361821120 and large['adapter_parameters']==8683520
assert len(tiny['checkpoints']['10000'])==len(large['cases'])==5
max_dot_error=0
for checkpoint,cases in tiny['checkpoints'].items():
 for case in cases:
  assert len(case['logits'])==len(case['probabilities'])==2048
  assert abs(sum(case['probabilities'])-1)<1e-10
  assert len(case['layers'])==4
  for layer in case['layers']:
   assert len(layer['joined'])==len(layer['output'])==128 and len(layer['heads'])==4
   joined=[]
   for head in layer['heads']:
    assert len(head['mixed'])==32 and abs(sum(head['shares'])-1)<1e-6
    joined+=head['mixed']
   assert joined==layer['joined']
  for key,w in case['candidate_vectors'].items():
   err=abs(sum(x*y for x,y in zip(case['final'],w))-case['logits'][int(key)])
   max_dot_error=max(max_dot_error,err);assert err<1e-4
 for case in cases[:3]:
  assert case['embeddings'][-1]==cases[0]['embeddings'][-1]
for case in large['cases']:
 assert len(case['final'])==len(case['embeddings'][-1])==960
 assert abs(case['sum_p']-1)<1e-10
data={'tiny':tiny,'large':large}
payload=json.dumps(data,separators=(',',':'),ensure_ascii=False,allow_nan=False).replace('<',chr(92)+'u003c')
html=(R/'bridge_template.html').read_text().replace('__BRIDGE_DATA__',payload).replace('__BRIDGE_SCRIPT__',(R/'bridge.js').read_text())
assert '__BRIDGE_DATA__' not in html
(R/'index.html').write_text(html)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
provenance=dict(date='2026-11-10',source='Real forward passes from supplied checkpoints, not illustrative vector snippets',tiny_sources=tiny['sources'],larger_base_repository='HuggingFaceTB/SmolLM2-360M',adapter_sha256=large['adapter_sha256'],adapter_count_verified_from_tensor_shapes=large['adapter_parameters'],base_count_verified_from_tensor_shapes=large['base_parameters'],maximum_tiny_dot_product_error=max_dot_error,recording_counts={'tiny':10,'larger_base':5},same_final_a_embedding_across_first_three_inputs=True,known_limits=['Offline snapshot explorer; arbitrary prompt inference is not running in this HTML.','Temperature calculations use recorded logits.','Demonstration sampling generator differs from app Python random generator.','RoPE compass and two-coordinate ranking diagram are explicitly illustrative.','Display values are rounded.','Numerical effects and text-prediction metrics are not scientific factual accuracy.'],files={p.name:sha(p) for p in [R/'tiny-recordings.json',R/'larger-recordings.json',R/'source-content.txt',R/'bridge.js']})
(R/'provenance.json').write_text(json.dumps(provenance,indent=2))
(R/'README.txt').write_text('Interactive abstraction bridge: open index.html directly. No network needed.\nReal recordings from five prompts, two tiny checkpoints and the SmolLM2 base.\nInitial data extraction requires existing local model Python environments; see\n01_extract_tiny.py and 02_extract_larger.py. Rebuild HTML: python3 03_build_bridge.py.\nThe supplied draft is preserved as source-content.txt. Numerical placeholders\nwere replaced with real values; corrected counts/caching/expressivity are noted\nin the document. Only the print summary is shown by the Print button.\n')
print(json.dumps({'status':'PASS','tiny_recordings':10,'larger_recordings':5,'max_dot_error':max_dot_error,'html_bytes':(R/'index.html').stat().st_size,'adapter_parameters':large['adapter_parameters']},indent=2))
