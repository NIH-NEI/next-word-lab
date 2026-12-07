"""Shared offline model loading, masked batches, LoRA and reference evaluation.
The first input is the native end-of-text boundary, used only as context. Score
all actual text pieces, never an invented paragraph-end target. Nonoverlapping
256-target blocks restart from the preceding token. Bits/byte uses original text
UTF-8 lengths, including every piece. Native token losses are within-model only.
"""
import gc,hashlib,json,math,os,random
from pathlib import Path
import numpy as np,torch
from transformers import AutoTokenizer,AutoModelForCausalLM,GenerationConfig
from peft import LoraConfig,get_peft_model,PeftModel
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads(Path(p).read_text())
def write(p,x):Path(p).parent.mkdir(parents=True,exist_ok=True);Path(p).write_text(json.dumps(x,indent=2)+'\n')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as s:
  for b in iter(lambda:s.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def seed(n):random.seed(n);np.random.seed(n);torch.manual_seed(n)
def release():gc.collect();torch.mps.empty_cache() if torch.backends.mps.is_available() else None
def open_base(root,key,device):
 cfg=load(root/'study_config.json')
 supplied=cfg.get('base_model_dir') or os.environ.get('SMOLLM_BASE_DIR')
 if not supplied:raise ValueError('Set --base-model-dir (or SMOLLM_BASE_DIR) to the pinned local SmolLM2 directory.')
 path=Path(supplied).expanduser().resolve()
 os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
 tok=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
 model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,trust_remote_code=False,dtype=torch.float32,attn_implementation='eager').to(device)
 model.config.use_cache=False
 return model,tok
def add_adapter(model,cfg):return get_peft_model(model,LoraConfig(r=cfg['lora']['rank'],lora_alpha=cfg['lora']['alpha'],target_modules=cfg['lora']['target_modules'],lora_dropout=0,bias='none',task_type='CAUSAL_LM'))
def boundary(tok):assert tok.eos_token_id is not None;return tok.eos_token_id
def text_blocks(text,tok,context):
 ids=[boundary(tok)]+tok.encode(text,add_special_tokens=False)
 return [ids[i:i+context+1] for i in range(0,len(ids)-1,context)]
def pack(blocks,pad,device):
 width=max(len(b)-1 for b in blocks);x=torch.full((len(blocks),width),pad,dtype=torch.long);y=torch.full_like(x,-100);mask=torch.zeros_like(x)
 for i,b in enumerate(blocks):n=len(b)-1;x[i,:n]=torch.tensor(b[:-1]);y[i,:n]=torch.tensor(b[1:]);mask[i,:n]=1
 return x.to(device),y.to(device),mask.to(device)
def eval_texts(model,tok,records,context,device,batch_size=8):
 """Identical independent right-padded windows, token-masked; execution batch8.
 Padding never contributes a target. No cache or cross-sequence information.
 Native losses are summed before normalization; minor floating summation changes
 relative to batch1 are permitted, not bit-identical GPU claims.
 """
 model.eval();loss=0.;correct=0;n=0;byte_count=sum(len(r['text'].encode('utf8')) for r in records);blocks=[b for r in records for b in text_blocks(r['text'],tok,context)]
 with torch.inference_mode():
  for offset in range(0,len(blocks),batch_size):
   batch=blocks[offset:offset+batch_size];x,y,m=pack(batch,boundary(tok),device);out=model(input_ids=x,attention_mask=m,use_cache=False).logits.float();loss+=float(torch.nn.functional.cross_entropy(out.flatten(0,1),y.flatten(),ignore_index=-100,reduction='sum').item());correct+=int(((out.argmax(-1)==y)&(y!=-100)).sum().item());n+=sum(len(b)-1 for b in batch)
 return {'sum_nll_nats':loss,'tokens':n,'utf8_bytes':byte_count,'cross_entropy_nats':loss/n,'bits_per_byte':loss/(math.log(2)*byte_count),'top1_accuracy':correct/n,'records':len(records),'execution_batch_size':batch_size}
def prompts_generate(model,tok,prompts,device,pieces=48,batch_size=4):
 """HF left-padding, independent sequence masks, trim each at its first EOS.
 Batch4 shares weight reads but never shares information between examples.
 """
 model.eval();model.config.use_cache=True;old_side=tok.padding_side;tok.padding_side='left'
 if tok.pad_token_id is None:tok.pad_token=tok.eos_token
 g=GenerationConfig(max_new_tokens=pieces,do_sample=False,num_beams=1,use_cache=True,repetition_penalty=1.,eos_token_id=tok.eos_token_id,pad_token_id=tok.pad_token_id,return_dict_in_generate=True,output_scores=True);rows=[]
 for offset in range(0,len(prompts),batch_size):
  batch=prompts[offset:offset+batch_size];inputs=tok([p['prompt'] for p in batch],return_tensors='pt',padding=True,add_special_tokens=True).to(device)
  with torch.inference_mode():out=model.generate(**inputs,generation_config=g)
  width=inputs.input_ids.shape[1]
  for j,p in enumerate(batch):
   ids=out.sequences[j,width:].tolist()
   if tok.eos_token_id in ids:ids=ids[:ids.index(tok.eos_token_id)+1]
   trace=[]
   for i,t in enumerate(ids):
    prob=out.scores[i][j].float().softmax(-1);trace.append({'id':t,'piece':tok.decode([t]),'probability':float(prob[t].item())})
   rows.append({**p,'completion':tok.decode(ids,skip_special_tokens=True),'first_12_piece_completion':tok.decode(ids[:12],skip_special_tokens=True),'ids':ids,'pieces':trace,'execution_batch_size':batch_size})
 tok.padding_side=old_side;model.config.use_cache=False;return rows
