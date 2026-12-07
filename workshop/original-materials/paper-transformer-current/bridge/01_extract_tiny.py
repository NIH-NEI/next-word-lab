"""Record real tiny-model activations for fixed prompts, with exact checkpoint provenance.
Uses the supplied app architecture/checkpoints, no training and no network.
Run with the existing next-word model Python environment.
"""
from pathlib import Path
import sys,json,hashlib,os
import torch
from tokenizers import Tokenizer
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
APP=Path(os.environ.get('NEXT_WORD_APP_DIR',str(ROOT.parents[1]/'app'))).resolve()
MODEL_DIR=Path(os.environ.get('NEXT_WORD_TINY_DIR',str(ROOT.parents[1]/'runtime/tiny'))).resolve()
sys.path.insert(0,str(APP))
from our_model import OurTransformer
torch.set_num_threads(2)
tok=Tokenizer.from_file(str(MODEL_DIR/'tokenizer.json'))
prompts=['Once upon a','Ben found a','Ben saw a','The dog chased the','The girl opened the']
data={'prompts':prompts,'vocab':[tok.decode([i],skip_special_tokens=False) for i in range(tok.get_vocab_size())],'checkpoints':{},'sources':[]}
with torch.inference_mode():
 for checkpoint in [0,10000]:
  file=MODEL_DIR/f'checkpoint-{checkpoint}.pt';saved=torch.load(file,map_location='cpu',weights_only=False)
  m=OurTransformer(saved['config']);m.load_state_dict(saved['model']);m.eval()
  cases=[]
  for prompt in prompts:
   ids=tok.encode(prompt).ids
   token=m.embedding(torch.tensor([ids]));pos=m.position(torch.arange(len(ids)))
   x=token+pos;layers=[]
   for b in m.blocks:
    before=x.clone();q,k,v=b.qkv(b.norm1(x)).chunk(3,-1)
    split=lambda a:a.reshape(1,len(ids),4,32).transpose(1,2)
    q,k,v=map(split,(q,k,v))
    scores=q@k.transpose(-1,-2)/(32**.5)
    shares=scores.masked_fill(torch.ones(len(ids),len(ids),dtype=torch.bool).triu(1),-float('inf')).softmax(-1)
    mix=shares@v;joined=mix.transpose(1,2).reshape(1,len(ids),128);projected=b.project(joined);residual=x+projected;ff=b.ff(b.norm2(residual));x=residual+ff
    layers.append(dict(heads=[dict(q=q[0,h,-1].tolist(),k=k[0,h,-1].tolist(),v=v[0,h,-1].tolist(),scores=scores[0,h,-1].tolist(),shares=shares[0,h,-1].tolist(),mixed=mix[0,h,-1].tolist()) for h in range(4)],joined=joined[0,-1].tolist(),projected=projected[0,-1].tolist(),before=before[0,-1].tolist(),residual=residual[0,-1].tolist(),refinement=ff[0,-1].tolist(),output=x[0,-1].tolist()))
   final=m.norm(x)[0,-1];logits=torch.nn.functional.linear(final,m.embedding.weight);normal=m(torch.tensor([ids])).logits[0,-1]
   assert torch.allclose(logits,normal,atol=1e-5,rtol=1e-5)
   p=logits.double().softmax(-1);top=logits.argsort(descending=True)[:12].tolist()
   refs=[]
   for word in [' time',' little',' store']:
    native=tok.encode(word).ids
    if len(native)==1:refs+=native
   candidates=sorted(set(top+refs))
   vectors={str(i):m.embedding.weight[i].tolist() for i in candidates}
   for i in candidates:
    assert abs(sum(float(a)*float(b) for a,b in zip(final.tolist(),vectors[str(i)]))-float(logits[i]))<1e-4
   cases.append(dict(prompt=prompt,ids=ids,pieces=[data['vocab'][i] for i in ids],embeddings=token[0].tolist(),positions=pos.tolist(),initial=(token+pos)[0].tolist(),layers=layers,final=final.tolist(),logits=logits.tolist(),probabilities=p.tolist(),top=top,candidate_vectors=vectors))
  data['checkpoints'][str(checkpoint)]=cases
  data['sources'].append(dict(checkpoint=checkpoint,file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
data['parameters']=1088256;data['width']=128;data['layers']=4;data['heads']=4;data['head_width']=32;data['context']=256
(OUT/'tiny-recordings.json').write_text(json.dumps(data,separators=(',',':')))
print('PASS: 10 real forward recordings; 4 layers ×4 heads; manual traces and candidate dot-products match model.',flush=True)
