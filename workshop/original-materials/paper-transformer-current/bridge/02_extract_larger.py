"""Record real SmolLM2-360M base representations; count exact base/adapter tensors.
Uses copied official safetensors and native tokenizer, no retraining or downloads.
"""
from pathlib import Path
import struct,json,math,hashlib,os
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
REPO=ROOT.parents[1]
BASE=Path(os.environ.get('SMOLLM_BASE_DIR',str(REPO/'runtime/smollm2-360m-base'))).resolve()
ADAPTER=Path(os.environ.get('SMOLLM_ADAPTER_DIR',str(REPO/'runtime/uveitis-adapter'))).resolve()
TINY=Path(os.environ.get('NEXT_WORD_TINY_DIR',str(REPO/'runtime/tiny'))).resolve()
torch.set_num_threads(2)
def tensor_count(path):
 with path.open('rb') as f:n=struct.unpack('<Q',f.read(8))[0];h=json.loads(f.read(n))
 return sum(math.prod(v['shape']) for k,v in h.items() if k!='__metadata__')
model=AutoModelForCausalLM.from_pretrained(BASE,local_files_only=True,dtype=torch.float32,attn_implementation='eager');model.eval()
tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
prompts=['Once upon a','Ben found a','Ben saw a','The dog chased the','The girl opened the'];cases=[]
with torch.inference_mode():
 for prompt in prompts:
  ids=tok.encode(prompt,add_special_tokens=False);t=torch.tensor([ids])
  out=model(input_ids=t,output_hidden_states=True,output_attentions=False,use_cache=False)
  emb=model.get_input_embeddings()(t)[0]
  logits=out.logits[0,-1];prob=logits.double().softmax(-1);top=logits.argsort(descending=True)[:8].tolist()
  cases.append(dict(prompt=prompt,ids=ids,pieces=[tok.decode([i],skip_special_tokens=False) for i in ids],embeddings=emb.tolist(),final=out.hidden_states[-1][0,-1].tolist(),top=[dict(id=i,text=tok.decode([i],skip_special_tokens=False),logit=float(logits[i]),p=float(prob[i])) for i in top],sum_p=float(prob.sum())))
base_count=tensor_count(BASE/'model.safetensors');adapter_count=tensor_count(ADAPTER/'adapter_model.safetensors')
meta=json.loads((TINY/'uveitis-model-info.json').read_text())
data=dict(name='SmolLM2-360M base',width=960,layers=32,query_heads=15,kv_heads=5,head_width=64,native_context=8192,app_context=256,vocab_size=49152,base_parameters=base_count,adapter_parameters=adapter_count,adapter_fraction=adapter_count/base_count,cases=cases,metrics=meta['metrics'],selected_pass=meta['selected_pass'],adapter_sha256=meta['adapter_sha256'])
(OUT/'larger-recordings.json').write_text(json.dumps(data,separators=(',',':')))
print('PASS: 5 real larger-model forward recordings; base',base_count,'adapter',adapter_count,flush=True)
