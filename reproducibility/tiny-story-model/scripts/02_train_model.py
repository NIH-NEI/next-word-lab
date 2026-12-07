"""Reproducible, resumable local training from random weights on open stories."""
import argparse,json,math,time,hashlib,os
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--data-dir',required=True,type=Path)
parser.add_argument('--steps',type=int,default=3000)
parser.add_argument('--resume',action='store_true')
parser.add_argument('--device',choices=['cpu','mps','cuda'],default='cpu')
args=parser.parse_args()
import numpy as np
import torch
from torch.nn import functional as F
from tokenizers import Tokenizer
from our_model import OurTransformer,CONFIG

DATA=args.data_dir.expanduser().resolve()
REPOSITORY=Path(__file__).resolve().parents[3]
if DATA==REPOSITORY or REPOSITORY in DATA.parents:parser.error('--data-dir must be outside the source checkout.')

def write_json(path,data):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,indent=2));tmp.replace(path)

def train(steps=3000,resume=False):
    torch.set_num_threads(4);torch.manual_seed(42)
    device=args.device
    tokenizer=Tokenizer.from_file(str(DATA/'tokenizer.json'))
    manifest=json.loads((DATA/'data_manifest.json').read_text())
    arrays={}
    for split in ['train','validation','test']:
        cache=DATA/f'{split}.npy'
        if not cache.exists():
            texts=json.loads((DATA/f'{split}.json').read_text())
            rows=tokenizer.encode_batch([s+'<end>' for s in texts])
            np.save(cache,np.array([i for row in rows for i in row.ids],dtype=np.int32))
        arrays[split]=torch.from_numpy(np.load(cache).astype(np.int64))
    config=CONFIG|{'vocab_size':tokenizer.get_vocab_size()}
    model=OurTransformer(config).to(device)
    optimizer=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.1)
    first_step=0;history=[];samples=[]
    if resume and (DATA/'resume.pt').exists():
        saved=torch.load(DATA/'resume.pt',map_location='cpu',weights_only=False)
        model.load_state_dict(saved['model']);optimizer.load_state_dict(saved['optimizer'])
        for values in optimizer.state.values():
            for k,v in values.items():
                if torch.is_tensor(v):values[k]=v.to(device)
        first_step=saved['step'];history=saved['history'];samples=saved['samples']
    parameters=sum(p.numel() for p in model.parameters())
    start_time=time.monotonic()
    def batch(split,generator=None):
        data=arrays[split];n=config['context'];ix=torch.randint(len(data)-n,(16,),generator=generator)
        return torch.stack([data[i:i+n] for i in ix]).to(device),torch.stack([data[i+1:i+n+1] for i in ix]).to(device)
    @torch.inference_mode()
    def loss_check(split):
        g=torch.Generator().manual_seed(2026);model.eval();total=0
        for _ in range(6):
            x,y=batch(split,g);total+=float(F.cross_entropy(model(x).logits.flatten(0,1),y.flatten()))
        return total/6
    @torch.inference_mode()
    def generate(prompt,seed=42,count=50):
        model.eval();ids=tokenizer.encode(prompt).ids;rng=torch.Generator().manual_seed(seed)
        for _ in range(count):
            logits=model(torch.tensor([ids[-config['context']:]],device=device)).logits[0,-1].float().cpu()
            # Report sampled outputs at an explicitly recorded 0.8 temperature.
            logits[0]=-float('inf');p=(logits/.8).softmax(-1)
            i=int(torch.multinomial(p,1,generator=rng));ids.append(i)
            if i==tokenizer.token_to_id('<end>'):break
        return tokenizer.decode(ids,skip_special_tokens=True)
    def save(step,filename):
        payload=dict(config=config,model={k:v.detach().cpu() for k,v in model.state_dict().items()},step=step,
                     name='Little English · 1M',history=history,samples=samples,seed=42,
                     manifest_sha256=hashlib.sha256((DATA/'data_manifest.json').read_bytes()).hexdigest(),
                     pretrained_weights=False,pretrained_tokenizer=False)
        temp=DATA/(filename+'.tmp');torch.save(payload,temp);temp.replace(DATA/filename)
        return payload
    prompts=['Once upon a time, there was a little','The little girl went to the','The dog was happy because']
    print(json.dumps(dict(device=device,parameters=parameters,tokens={k:len(v) for k,v in arrays.items()})),flush=True)
    for step in range(first_step,steps+1):
        if step%100==0 or step==steps:
            tr,va=loss_check('train'),loss_check('validation')
            row=dict(step=step,train=tr,validation=va,seconds=round(time.monotonic()-start_time,1))
            history.append(row)
            if step in [0,100,500,1000,2000,3000,steps]:
                samples.append(dict(step=step,temperature=.8,seed=42,outputs=[generate(p) for p in prompts]))
                save(step,f'checkpoint-{step}.pt')
            payload=save(step,'model.pt')
            # Recovery includes the exact model/optimizer pair at this point.
            torch.save(payload|{'optimizer':optimizer.state_dict()},DATA/'resume.pt')
            report=dict(name='Little English · 1M',step=step,target_steps=steps,parameters=parameters,
                        config=config,history=history,samples=samples,device=device,
                        source=manifest,training=step<steps,quality='Needs review of generated examples; loss alone does not establish English ability.')
            write_json(DATA/'training_report.json',report)
            print(json.dumps(row),flush=True)
        if step==steps:break
        model.train()
        lr=.001*min(1,(step+1)/100)*(.1+.9*.5*(1+math.cos(math.pi*min(step,steps)/steps)))
        for group in optimizer.param_groups:group['lr']=lr
        x,y=batch('train');optimizer.zero_grad(set_to_none=True)
        loss=F.cross_entropy(model(x).logits.flatten(0,1),y.flatten())
        loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.0);optimizer.step()
    report['test_loss']=loss_check('test');report['training']=False
    write_json(DATA/'training_report.json',report)
    print('TRAINING COMPLETE',flush=True)

if __name__=='__main__':
    if args.steps<1:parser.error('--steps must be positive')
    train(args.steps,args.resume)
