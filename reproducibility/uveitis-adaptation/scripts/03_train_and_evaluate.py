#!/usr/bin/env python3
"""Fine-tune a fresh original360M base on Caspi prose, select and evaluate.
Example: python scripts/03_train_and_evaluate.py --work-dir /local/study --base-model-dir /local/base --device cpu
Frozen recipe: seed42, rank16/alpha32 on7 linear-map types; AdamW1e-4 cosine
ending1e-5 over maximum8 passes; batch4 via token-weighted microbatch1; clip1.
Save adapter every pass; validation every pass; stop after2 consecutive passes
without a new minimum. Include original/pass0 as candidate. Test and Wikipedia
reference scored AFTER locking selection. No full-corpus refit. Native pieces,
context256, float32. Training targets cover each actual training-text piece once
per complete pass. Epoch-boundary resume snapshots include optimizer and RNG.
So what: choose an actual saved model using checking error, not attractive prose.
Different source years and same-paper splits limit generalization claims.
"""
import sys,math,time,random,hashlib,json,shutil
from pathlib import Path
from portable_paths import arguments
a=arguments(__doc__,training=True);R=a.work_dir;R.mkdir(parents=True,exist_ok=True)
if (R/'reports/results.json').exists():raise SystemExit('Completed study preserved; choose another --work-dir.')
a.base_model_dir=a.base_model_dir.expanduser().resolve()
import experiment_common as c
import torch
from peft import PeftModel,get_peft_model_state_dict,set_peft_model_state_dict
torch.set_num_threads(4)
from verify_inputs import verify_base
verify_base(a.base_model_dir)
config_source=Path(__file__).resolve().parents[1]/'study_config.json'
if not (R/'study_config.json').exists():shutil.copyfile(config_source,R/'study_config.json')
cfg=c.load(R/'study_config.json');cfg['base_model_dir']=str(a.base_model_dir.expanduser().resolve());c.write(R/'study_config.json',cfg)
if (R/'reports/results.json').exists():raise SystemExit('Completed study preserved. Use another phase for a new run.')
cfg=c.load(R/'study_config.json');ledger=c.load(R/'data/paragraph_ledger.json');splits={s:[r for r in ledger if r['split']==s] for s in ['train','validation','test']};key='smollm2-360m-base';c.seed(42)
model,tok=c.open_base(R,key,a.device);text='\n\n'.join(r['text'] for r in splits['train']);blocks=c.text_blocks(text,tok,256);c.write(R/'data/training_blocks.json',blocks)
files={str(p.relative_to(R)):c.sha(p) for p in [R/'study_config.json',R/'publications.json',R/'inventory.json',R/'data/paragraph_ledger.json',R/'data/training_blocks.json']}
c.write(R/'reports/training_provenance.json',{'files':files,'base':{'repository':cfg['base_repository'],'revision':cfg['base_revision'],'local_files':{p.name:c.sha(p) for p in a.base_model_dir.glob('*') if p.is_file() and p.suffix in ['.json','.safetensors','.txt']}},'blocks':len(blocks),'targets_per_pass':sum(len(b)-1 for b in blocks),'split_counts':{s:len(v) for s,v in splits.items()},'device':a.device,'optional_inputs':{name:({'sha256':c.sha(path)} if path else {'status':'not supplied'}) for name,path in [('general_reference',a.reference_json),('completion_prompts',a.prompts_json)]}})
base_val=c.eval_texts(model,tok,splits['validation'],256,a.device)
model=c.add_adapter(model,cfg);params=[p for p in model.parameters() if p.requires_grad];opt=torch.optim.AdamW(params,lr=cfg['learning_rate'],betas=(.9,.95),weight_decay=.01);rng=torch.Generator().manual_seed(42);total=math.ceil(len(blocks)/4)*cfg['epochs'];step=0;history=[{'pass':0,'validation':base_val}];best=history[0];no_improve=0;first=0;elapsed=0;resume=R/'models/resume.pt'
if resume.exists():
 state=torch.load(resume,map_location='cpu',weights_only=False);assert state['files']==files;c.set_peft_model_state_dict(model,state['adapter']) if hasattr(c,'set_peft_model_state_dict') else set_peft_model_state_dict(model,state['adapter']);opt.load_state_dict(state['optimizer']);rng.set_state(state['rng']);history=state['history'];step=state['step'];first=state['pass'];elapsed=state['elapsed_seconds'];best=min(history,key=lambda r:(r['validation']['bits_per_byte'],r['pass']));no_improve=first-best['pass']
start=time.perf_counter()
for epoch in range(first,cfg['epochs']):
 if no_improve>=cfg['patience']:break
 model.train();order=torch.randperm(len(blocks),generator=rng).tolist();loss_sum=0.;tokens=0
 for offset in range(0,len(order),4):
  group=[blocks[i] for i in order[offset:offset+4]];n=sum(len(b)-1 for b in group);lr=cfg['learning_rate']*(.1+.9*.5*(1+math.cos(math.pi*step/max(1,total-1))))
  for g in opt.param_groups:g['lr']=lr
  opt.zero_grad(set_to_none=True);values=[]
  for b in group:
   x,y,mask=c.pack([b],c.boundary(tok),a.device);logits=model(input_ids=x,attention_mask=mask,use_cache=False).logits.float();loss=torch.nn.functional.cross_entropy(logits.flatten(0,1),y.flatten(),reduction='sum');(loss/n).backward();values.append(loss.detach());del logits,loss
  torch.nn.utils.clip_grad_norm_(params,1.);opt.step();loss_sum+=float(torch.stack(values).sum().item());tokens+=n;step+=1
  if (offset//4)%10==0:c.write(R/'reports/progress.json',{'state':'training','pass':epoch+1,'maximum_passes':cfg['epochs'],'groups_completed':math.ceil((offset+1)/4),'groups_per_pass':math.ceil(len(blocks)/4),'history':history,'elapsed_seconds':elapsed+time.perf_counter()-start})
 folder=R/'models/checkpoints'/f'pass-{epoch+1:02d}';model.save_pretrained(folder,safe_serialization=True)
 row={'pass':epoch+1,'updates':step,'practice_error_nats':loss_sum/tokens,'target_tokens':tokens,'validation':c.eval_texts(model,tok,splits['validation'],256,a.device),'adapter_sha256':c.sha(folder/'adapter_model.safetensors'),'elapsed_seconds':elapsed+time.perf_counter()-start};history.append(row)
 if row['validation']['bits_per_byte']<best['validation']['bits_per_byte']:best=row;no_improve=0
 else:no_improve+=1
 c.write(R/'reports/history.json',history);resume.parent.mkdir(parents=True,exist_ok=True);state={'files':files,'adapter':{k:v.detach().cpu() for k,v in get_peft_model_state_dict(model).items()},'optimizer':opt.state_dict(),'rng':rng.get_state(),'history':history,'step':step,'pass':epoch+1,'elapsed_seconds':elapsed+time.perf_counter()-start};torch.save(state,resume)
 print('PASS',epoch+1,'practice',round(row['practice_error_nats'],4),'validation',round(row['validation']['bits_per_byte'],5),'best',best['pass'],'seconds',round(row['elapsed_seconds']),flush=True)
# Lock selection before any test scoring. Keep best original if adaptation hurts.
c.write(R/'reports/selection.json',best)
if best['pass']:
 shutil.copytree(R/'models/checkpoints'/f"pass-{best['pass']:02d}",R/'selected_adapter',dirs_exist_ok=True)
del model,opt,params; c.release()
prompts=c.load(a.prompts_json) if a.prompts_json else None;wiki=c.load(a.reference_json) if a.reference_json else None;results={}
for variant in ['original','uveitis']:
 model,tok=c.open_base(R,key,a.device)
 if variant=='uveitis' and best['pass']:model=PeftModel.from_pretrained(model,R/'selected_adapter',is_trainable=False).to(a.device)
 metrics={s:c.eval_texts(model,tok,splits[s],256,a.device) for s in ['validation','test']};metrics['wiki']=c.eval_texts(model,tok,wiki,256,a.device) if wiki else {'status':'not run; no --reference-json supplied'};rows=c.prompts_generate(model,tok,prompts,a.device,pieces=48) if prompts else [];results[variant]={'metrics':metrics,'completions':rows};c.write(R/'reports'/f'{variant}.json',results[variant]);del model;c.release()
c.write(R/'reports/results.json',{'selected_pass':best['pass'],'passes_run':history[-1]['pass'],'history':history,'comparisons':results});c.write(R/'reports/progress.json',{'state':'complete','selected_pass':best['pass']});print('COMPLETE selected',best['pass'],flush=True)
