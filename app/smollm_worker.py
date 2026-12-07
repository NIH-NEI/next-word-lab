"""Local offline inference worker. JSON-lines stdin/stdout; models load once.
Uses research environment dependencies, never trains or downloads models.
Original and uveitis share frozen base; disable_adapter selects the original.
"""
import sys,json,random,math,contextlib,os
from pathlib import Path
from base_assets import ensure_base
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
from peft import PeftModel
ROOT=Path(__file__).resolve().parent.parent
BASE=Path(os.environ.get('SMOLLM_BASE_DIR',str(ROOT/'assets/smollm2-360m-base')))
ADAPTER=Path(os.environ.get('SMOLLM_ADAPTER_DIR',str(ROOT/'assets/uveitis-adapter')))
torch.set_num_threads(int(os.environ.get('TORCH_THREADS','2')))
model=tok=None

def predict(d):
 global model,tok
 if model is None:
  ensure_base(BASE)
  tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
  base=AutoModelForCausalLM.from_pretrained(BASE,local_files_only=True,dtype=torch.float32,attn_implementation='eager')
  model=PeftModel.from_pretrained(base,ADAPTER,is_trainable=False)
  device=os.environ.get('MODEL_DEVICE') or ('cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu');model.to(device);model.eval()
 device=next(model.parameters()).device
 prompt=str(d.get('prompt',''));ids=d.get('generated_ids',[]);variant=d.get('variant','base');temperature=float(d.get('temperature',0))
 if variant not in ['base','uveitis']:raise ValueError('Choose base or uveitis.')
 if not prompt.strip() or len(prompt)>12000:raise ValueError('Use a sentence beginning of 1–12,000 characters.')
 if not isinstance(ids,list) or len(ids)>256 or any(type(i)!=int or not 0<=i<len(tok) for i in ids):raise ValueError('Invalid generated pieces.')
 if not math.isfinite(temperature) or not 0<=temperature<=2:raise ValueError('Temperature must be 0–2.')
 all_ids=tok.encode(prompt,add_special_tokens=False)+ids;window=all_ids[-256:]
 with torch.inference_mode(),(model.disable_adapter() if variant=='base' else contextlib.nullcontext()):
  logits=model(input_ids=torch.tensor([window],device=device),use_cache=False).logits[0,-1].float().cpu().double()
 p=(logits/(temperature if temperature>0 else 1.)).softmax(-1);ordered,candidates=p.sort(descending=True)
 rng=random.Random(42)
 for _ in range(len(ids)+1):draw=rng.random()
 cumulative=ordered.cumsum(0);cumulative[-1]=1.;rank=0 if temperature==0 else int(torch.searchsorted(cumulative,draw));pick=int(candidates[rank])
 piece=lambda i:tok.decode([i],skip_special_tokens=False)
 return dict(variant=variant,temperature=temperature,top=[dict(id=int(i),text=piece(int(i)),p=float(v)) for v,i in zip(ordered[:6],candidates[:6])],chosen=dict(id=pick,text=piece(pick),p=float(p[pick]),rank=rank+1),done=pick==tok.eos_token_id,generated_text=tok.decode(ids,skip_special_tokens=True),vocab=len(tok),dropped=max(0,len(all_ids)-256),reading=len(window),device=str(device))
for line in sys.stdin:
 try:
  # All library progress/logs go to stderr; stdout is strictly machine-readable.
  with contextlib.redirect_stdout(sys.stderr):result=predict(json.loads(line))
  print(json.dumps(result,allow_nan=False),flush=True)
 except Exception as e:print(json.dumps({'error':str(e)}),flush=True)
