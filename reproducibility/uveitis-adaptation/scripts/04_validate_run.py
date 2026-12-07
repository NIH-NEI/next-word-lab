"""Audit a local run; write numeric metadata without redistributing article text.

Checks frozen inputs, page/source provenance, group boundaries, shared20-word
runs, train-only blocks, token coverage, validation selection and adapter identity.
This does not replace manual OCR/source review or assess scientific factuality.
"""
from pathlib import Path
from portable_paths import arguments
a=arguments(__doc__,training=True);R=a.work_dir
import json,math,re
import experiment_common as c
from verify_inputs import verify_base
from transformers import AutoTokenizer
checks=[]
def check(name,value):checks.append({'check':name,'pass':bool(value)})
prov=c.load(R/'reports/training_provenance.json');results=c.load(R/'reports/results.json');ledger=c.load(R/'data/paragraph_ledger.json');inventory=c.load(R/'inventory.json')
expected=c.load(Path(__file__).resolve().parents[1]/'source-inventory.json');expected={r['id']:r for r in expected}
for row in inventory:
 check('Source PDF '+row['id'],c.sha(R/'sources'/f"{row['id']}.pdf")==row['sha256']==expected[row['id']]['sha256'])
for name,digest in prov['files'].items():check('Frozen '+name,c.sha(R/name)==digest)
check('All14 sources present',set(expected)=={r['id'] for r in inventory}=={r['paper'] for r in ledger})
check('All14 sources contribute training',set(expected)=={r['paper'] for r in ledger if r['split']=='train'})
groups={};seen={};cross=[]
for row in ledger:
 groups.setdefault(row['group'],set()).add(row['split'])
 words=re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)*",row['text'].lower())
 for i in range(len(words)-19):
  signature=tuple(words[i:i+20])
  if signature in seen and seen[signature]!=row['split']:cross.append(signature)
  seen[signature]=row['split']
check('Related groups never cross partitions',all(len(s)==1 for s in groups.values()))
check('No shared20-word run crosses partitions',not cross)
verify_base(a.base_model_dir);check('Pinned base bytes unchanged',True)
tok=AutoTokenizer.from_pretrained(a.base_model_dir,local_files_only=True)
blocks=c.text_blocks('\n\n'.join(r['text'] for r in ledger if r['split']=='train'),tok,256)
check('Training blocks reconstructed from train only',blocks==c.load(R/'data/training_blocks.json'))
check('Targets per pass cover exactly the training text',sum(len(b)-1 for b in blocks)==prov['targets_per_pass'])
for row in results['history'][1:]:
 check('Checkpoint pass '+str(row['pass']),c.sha(R/'models/checkpoints'/f"pass-{row['pass']:02d}"/'adapter_model.safetensors')==row['adapter_sha256'])
 check('Full coverage pass '+str(row['pass']),row['target_tokens']==prov['targets_per_pass'])
best=min(results['history'],key=lambda row:(row['validation']['bits_per_byte'],row['pass']))
check('Selection uses validation minimum including original',best['pass']==results['selected_pass']==c.load(R/'reports/selection.json')['pass'])
if best['pass']:check('Selected adapter is the actual saved checkpoint',c.sha(R/'selected_adapter/adapter_model.safetensors')==best['adapter_sha256'])
for variant,value in results['comparisons'].items():
 for split,metric in value['metrics'].items():
  if 'sum_nll_nats' in metric:check(variant+' '+split+' byte-normalization arithmetic',math.isclose(metric['bits_per_byte'],metric['sum_nll_nats']/math.log(2)/metric['utf8_bytes'],rel_tol=1e-10))
report={'status':'PASS' if all(row['pass'] for row in checks) else 'FAIL','checks':checks,'scope':'Mechanical local-run validation; not scientific-accuracy evaluation.'}
c.write(R/'reports/portable-validation.json',report)
print(json.dumps(report,indent=2))
if report['status']!='PASS':raise SystemExit(1)
