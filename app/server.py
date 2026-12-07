"""The Next Word Lab: story-only, local, visual teaching with real checkpoints."""
import re, math, os
from urllib.parse import urlsplit
from cloud_storage import restore_workspace, persist_saved_model, delete_persisted_model
from collections import defaultdict,Counter
import json
import random
import threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import torch
from tokenizers import Tokenizer
from our_model import OurTransformer
from smollm_bridge import smollm_predict

ROOT=Path(__file__).resolve().parent;DATA=ROOT/'model'
torch.set_num_threads(int(os.environ.get('TORCH_THREADS','2')))
LOCK=threading.RLock();CACHE={};PREVIEWS={}; PRACTICE=None
TOKENIZER=Tokenizer.from_file(str(DATA/'tokenizer.json'))
STORY=(DATA/'example_story.txt').read_text()
SOURCE=TOKENIZER.encode(STORY)
PREFIX_IDS=SOURCE.ids[:8]
PREFIX=TOKENIZER.decode(PREFIX_IDS,skip_special_tokens=False)
TARGET=SOURCE.ids[8]
STEPS=sorted(int(p.stem.split('-')[1]) for p in DATA.glob('checkpoint-*.pt'))
REPORT=json.loads((DATA/'training_report.json').read_text())

def load(step):
    if step not in STEPS:raise ValueError('Choose one of the saved learning steps.')
    if step not in CACHE:
        saved=torch.load(DATA/f'checkpoint-{step}.pt',map_location='cpu',weights_only=False)
        m=OurTransformer(saved['config']);m.load_state_dict(saved['model']);m.eval()
        CACHE[step]=m
    return CACHE[step]

def text(ids):return TOKENIZER.decode(ids,skip_special_tokens=False)

def info():
    pieces=[dict(text=text([i]),id=i) for i in SOURCE.ids[:24]]
    files=[dict(name='model-empty.bin',bytes=0,kind='Empty example file',step=None),
           dict(name='model-start.pt',bytes=(DATA/'checkpoint-0.pt').stat().st_size,kind='Random starting numbers',step=0),
           dict(name='model-trained.pt',bytes=(DATA/'model.pt').stat().st_size,kind='Learned numbers',step=max(STEPS)),
           dict(name='word-pieces.json',bytes=(DATA/'tokenizer.json').stat().st_size,kind='Piece names and lookup IDs',step=None)]
    return dict(batch_stretches=json.loads((DATA/'batch_stretches.json').read_text()),batch_example=json.loads((DATA/'batch_example.json').read_text()),story=STORY,short_story=' '.join(STORY.split()[:54]),prefix=PREFIX,
                pieces=pieces,target=dict(text=text([TARGET]),id=TARGET),steps=STEPS,
                files=files,parameters=REPORT['parameters'],vocab=TOKENIZER.get_vocab_size(),
                training_stories=REPORT['source']['split_counts']['train'],
                check_stories=REPORT['source']['split_counts']['validation'],
                test_stories=REPORT['source']['split_counts']['test'],
                history=REPORT['history'],examples=REPORT['samples'])

def choose(probabilities,seed,index):
    ordered,ids=probabilities.sort(descending=True);cumulative=ordered.cumsum(0);cumulative[-1]=1
    rng=random.Random(seed)
    for _ in range(index+1):draw=rng.random()
    rank=int(torch.searchsorted(cumulative,draw));chosen=int(ids[rank])
    return chosen,draw,rank,ordered,ids,cumulative

def temperature_choice(logits,temperature,seed,index):
    temperature=float(temperature)
    if not math.isfinite(temperature) or not 0<=temperature<=2:raise ValueError('Temperature must be between 0 and 2.')
    p=(logits.double()/(temperature if temperature>0 else 1.)).softmax(-1)
    picked,draw,rank,ordered,ids,cumulative=choose(p,seed,index)
    if temperature==0:
        picked=int(logits.argmax());draw=None;rank=int((ids==picked).nonzero()[0])
    return p,picked,draw,rank,ordered,ids,cumulative

@torch.inference_mode()
def predict(data):
    prompt=str(data.get('prompt',PREFIX))
    if not prompt.strip() or len(prompt)>30000:raise ValueError('Enter up to 30,000 characters. Only the last 256 pieces fit in this model’s reading window.')
    extra=data.get('generated_ids',[])
    if not isinstance(extra,list) or len(extra)>256 or any(type(i) is not int or not 0<=i<TOKENIZER.get_vocab_size() for i in extra):raise ValueError('Invalid generated pieces.')
    step=int(data.get('checkpoint',max(STEPS)));seed=int(data.get('seed',42));index=int(data.get('draw_index',0))
    if not 0<=seed<=999999 or not 0<=index<=256:raise ValueError('Use a draw number from 0 to 999999.')
    with LOCK:
        m=load(step);all_ids=TOKENIZER.encode(prompt).ids+extra;ids=all_ids[-256:]
        x=torch.tensor([ids]);mute=data.get('mute');hook=None
        if mute is not None:
            layer,head=map(int,mute)
            if not 0<=layer<4 or not 0<=head<4:raise ValueError('Invalid attention head.')
            def quiet(module,args):
                joined=args[0].clone();joined[:,:,head*32:(head+1)*32]=0
                return (joined,)
            hook=m.blocks[layer].project.register_forward_pre_hook(quiet)
        try:out=m(x,output_attentions=True,output_hidden_states=True)
        finally:
            if hook:hook.remove()
        temperature=float(data.get('temperature',0))
        p,picked,draw,rank,ordered,candidates,cumulative=temperature_choice(out.logits[0,-1],temperature,seed,index)
        emb=m.embedding(x)[0];mix=out.attentions[0][0].mean(0)[-1]
        visible=[]
        for pos in range(max(0,len(ids)-12),len(ids)):
            i=ids[pos];visible.append(dict(text=text([i]),id=i,share=float(mix[pos]),
                                          numbers=emb[pos,:8].tolist()))
        top=[];total=0.0
        for chance,i in zip(ordered[:6].tolist(),candidates[:6].tolist()):
            top.append(dict(id=i,text=text([i]),p=chance,start=total,end=total+chance));total+=chance
        return dict(pieces=visible,hidden_share=max(0.,1-sum(row['share'] for row in visible)),
                    hidden_count=len(ids)-len(visible),dropped=len(all_ids)-len(ids),
                    pattern=out.hidden_states[-1][0,-1,:8].tolist(),top=top,other_p=max(0.,1-total),
                    chosen=dict(id=picked,text=text([picked]),p=float(p[picked]),rank=rank+1,
                                start=0. if rank==0 else float(cumulative[rank-1]),end=float(cumulative[rank])),
                    temperature=temperature,draw=draw,seed=seed,index=index,done=picked in [0,1],checkpoint=step,
                    input_pieces=len(all_ids),window_limit=256,read_text=text(ids),full_probability_sum=float(p.sum()),target_p=float(p[TARGET]),mute=mute,probabilities=p.tolist() if data.get('all_chances') else None)

@torch.inference_mode()
def layer_trace(data):
    prompt=str(data.get('prompt',PREFIX))[:30000]
    extra=data.get('generated_ids',[])
    if not isinstance(extra,list) or len(extra)>256 or any(type(i) is not int or not 0<=i<TOKENIZER.get_vocab_size() for i in extra):raise ValueError('Invalid generated pieces.')
    ids=(TOKENIZER.encode(prompt).ids+extra)[-256:]
    if not ids:raise ValueError('Enter some text.')
    with LOCK:
        m=load(10000);x=m.embedding(torch.tensor([ids]))+m.position(torch.arange(len(ids)))
        layers=[]
        for number,b in enumerate(m.blocks,1):
            before=x.clone();q,k,v=b.qkv(b.norm1(x)).chunk(3,-1)
            split=lambda z:z.reshape(1,len(ids),4,32).transpose(1,2)
            q,k,v=map(split,(q,k,v));a=q@k.transpose(-1,-2)/(32**.5)
            a=a.masked_fill(torch.ones(len(ids),len(ids),dtype=torch.bool).triu(1),-float('inf')).softmax(-1)
            heads=a@v;joined=heads.transpose(1,2).reshape(1,len(ids),128)
            projected=b.project(joined);residual=x+projected;ff=b.ff(b.norm2(residual));x=residual+ff
            layers.append(dict(layer=number,heads=[dict(values=heads[0,h,-1].tolist(),shares=a[0,h,-1].tolist()) for h in range(4)],
                               joined=joined[0,-1].tolist(),projected=projected[0,-1].tolist(),before=before[0,-1].tolist(),
                               residual=residual[0,-1].tolist(),refinement=ff[0,-1].tolist(),output=x[0,-1].tolist()))
        final=m.norm(x);actual=m(torch.tensor([ids])).logits
        logits=torch.nn.functional.linear(final,m.embedding.weight)
        return dict(prompt=prompt,pieces=[text([i]) for i in ids],layers=layers,final=final[0,-1].tolist(),
                    matches_normal_model=bool(torch.allclose(logits,actual,atol=1e-5,rtol=1e-5)))

@torch.inference_mode()
def snapshot(step):
    step=int(step)
    with LOCK:
        if step in PREVIEWS:return PREVIEWS[step]
        m=load(step);initial=load(0);token=PREFIX_IDS[-1]
        trace=predict(dict(prompt=PREFIX,checkpoint=step,seed=42,temperature=1))
        ids=[];generated=''
        for index in range(12):
            raw=(PREFIX_IDS+ids)[-256:]
            probs=m(torch.tensor([raw])).logits[0,-1].double().softmax(-1)
            i,*_=choose(probs,42,index)
            if i in [0,1]:break
            ids.append(i);generated+=text([i])
        row=next((r for r in reversed(REPORT['history']) if r['step']==step),None)
        result=dict(step=step,trace=trace,prefix=PREFIX,generated=generated,
                    preview_settings='Seed 42; full next-piece chances, unchanged by a variety setting.',
                    token=dict(text=text([token]),id=token,before=initial.embedding.weight[token,:8].tolist(),
                               numbers=m.embedding.weight[token,:8].tolist()),
                    error=row,model_bytes=(DATA/f'checkpoint-{step}.pt').stat().st_size)
        PREVIEWS[step]=result
        return result

def practice(step):
    """A separate, deterministic demonstration run; never changes saved checkpoints."""
    global PRACTICE
    step=int(step)
    if not 0<=step<=10000:raise ValueError('Choose 0–10000 practice steps.')
    with LOCK:
        if PRACTICE is None or step<PRACTICE['step']:
            import copy
            m=copy.deepcopy(load(0));m.train()
            PRACTICE=dict(model=m,optimizer=torch.optim.AdamW(m.parameters(),lr=.001),step=0,history=[])
        run=PRACTICE;m=run['model'];opt=run['optimizer']
        raw=(SOURCE.ids+[1])[:257];x=torch.tensor([raw[:-1]]);y=torch.tensor(raw[1:])
        def error():
            with torch.no_grad():return float(torch.nn.functional.cross_entropy(m(x).logits.flatten(0,1),y))
        if not run['history']:run['history'].append(dict(step=0,train=error()))
        while run['step']<step:
            opt.zero_grad();loss=torch.nn.functional.cross_entropy(m(x).logits.flatten(0,1),y)
            loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1.0);opt.step();run['step']+=1
            if run['step']%10==0 or run['step']==step:run['history'].append(dict(step=run['step'],train=error()))
        with torch.inference_mode():
            t=PREFIX_IDS[-1];ids=[]
            for index in range(12):
                probs=m(torch.tensor([(PREFIX_IDS+ids)[-256:]])).logits[0,-1].double().softmax(-1)
                i,*_=choose(probs,42,index)
                if i in [0,1]:break
                ids.append(i)
            return dict(step=step,prefix=PREFIX,generated=text(ids),token=dict(text=text([t]),id=t,numbers=m.embedding.weight[t,:8].tolist()),
                        history=run['history'],model_bytes=(DATA/'checkpoint-0.pt').stat().st_size,error=run['history'][-1],practice=True)

@torch.inference_mode()
def graph(data):
    step=int(data.get('checkpoint',10000));limit=max(5,min(2048,int(data.get('count',20))))
    token=int(data.get('token',PREFIX_IDS[-1]))
    if not 0<=token<TOKENIZER.get_vocab_size():raise ValueError('Invalid token ID.')
    with LOCK:
        w=load(step).embedding.weight.float();unit=torch.nn.functional.normalize(w,dim=1)
        scores=unit@unit[token];ids=scores.argsort(descending=True)[:limit]
        # Fixed projection across all tokens: expanding the view does not rearrange nodes.
        centered=w-w.mean(0);_,_,v=torch.linalg.svd(centered,full_matrices=False);xy=centered@v[:2].T
        scale=xy.std(0)*3
        comparisons=[]
        for sample in [' little',' boy',' girl',' dog']:
            encoded=TOKENIZER.encode(sample).ids
            if len(encoded)!=1:continue
            sample_id=encoded[0];near=(unit@unit[sample_id]).argsort(descending=True)[1:5]
            comparisons.append(dict(text=text([sample_id]),neighbors=[text([int(i)]) for i in near]))
        return dict(comparisons=comparisons,nodes=[dict(id=int(i),text=text([int(i)]),similarity=float(scores[i]),x=float(xy[i,0]/scale[0]),y=float(xy[i,1]/scale[1])) for i in ids],
                    focus=token,total=len(w),dimensions=w.shape[1],checkpoint=step)

LESSON=None

def lesson():
    global LESSON
    with LOCK:
        if LESSON is not None:return LESSON
        import copy
        examples=json.loads((DATA/'teaching_examples.json').read_text())
        m=copy.deepcopy(load(0));m.eval()
        def measure(story):
            ids=TOKENIZER.encode(story).ids[:65]
            x=torch.tensor([ids[:-1]]);y=torch.tensor(ids[1:])
            with torch.no_grad():
                out=m(x).logits[0];p=out[0].double().softmax(-1)
                # An explicit first-position example: no future pieces can be read.
                target=ids[1];loss=float(torch.nn.functional.cross_entropy(out,y))
                vals,ind=p.topk(3)
                return dict(prefix=text(ids[:1]),target=text([target]),target_p=float(p[target]),error=loss,
                            top=[dict(text=text([int(i)]),p=float(v),score=float(out[0,int(i)])) for v,i in zip(vals,ind)])
        before={k:measure(v) for k,v in examples.items()}
        ids=TOKENIZER.encode(examples['train']).ids[:65];m.train()
        opt=torch.optim.AdamW(m.parameters(),lr=.001)
        opt.zero_grad();out=m(torch.tensor([ids[:-1]])).logits[0]
        loss=torch.nn.functional.cross_entropy(out,torch.tensor(ids[1:]));loss.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(),1.);opt.step();m.eval()
        after={k:measure(v) for k,v in examples.items()}
        LESSON=dict(examples=examples,before=before,after=after)
        return LESSON

SEARCH=None
SEARCH_LOCK=threading.Lock()

def normalize_words(value):return ' '.join(re.findall(r"[a-z0-9]+(?:'[a-z]+)?",value.lower()))

def search_index():
    global SEARCH
    with SEARCH_LOCK:
        if SEARCH is not None:return SEARCH
        corpus=json.loads((DATA/'detective-corpus.json').read_text());sentences=[];postings=defaultdict(list)
        for story in corpus:
            if normalize_words(story['text'])==normalize_words(STORY):continue
            for sentence in re.split(r'(?<=[.!?])\s+',story['text']):
                norm=normalize_words(sentence)
                if not norm:continue
                i=len(sentences);words=set(norm.split())
                sentences.append(dict(text=sentence.strip(),norm=norm,words=words,split=story['split'],story=story['story']))
                for word in words:postings[word].append(i)
        SEARCH=(corpus,sentences,postings)
        return SEARCH

def detective(data):
    query=str(data.get('text','')).strip();scope=data.get('scope','train')
    if not query or len(query)>1500:raise ValueError('Enter up to 1,500 characters to investigate.')
    if scope not in ['train','all']:raise ValueError('Choose training or all splits.')
    norm=normalize_words(query);words=set(norm.split())
    if len(words)<3:raise ValueError('Use at least three different words for a useful comparison.')
    corpus,sentences,postings=search_index();candidate=Counter()
    # Rare words first; bounded candidate ranking, then transparent word overlap.
    for word in sorted(words,key=lambda w:len(postings.get(w,[])))[:12]:
        weight=math.log(1+len(sentences)/(1+len(postings.get(word,[]))))
        for i in postings.get(word,[]):
            row=sentences[i]
            if scope=='all' or row['split']=='train':candidate[i]+=weight
    ranked=[]
    for i,_ in candidate.most_common(800):
        row=sentences[i];union=words|row['words'];score=len(words&row['words'])/len(union)
        ranked.append(dict(text=row['text'],split=row['split'],story=row['story'],overlap=score))
    ranked.sort(key=lambda r:r['overlap'],reverse=True)
    exact=[];normalized=[]
    for row in corpus:
        if scope!='all' and row['split']!='train':continue
        if normalize_words(row['text'])==normalize_words(STORY):continue
        if query in row['text']:exact.append(dict(split=row['split'],story=row['story']))
        if (' '+norm+' ') in (' '+normalize_words(row['text'])+' '):normalized.append(dict(split=row['split'],story=row['story']))
    return dict(query=query,scope=scope,literal_match_count=len(exact),normalized_match_count=len(normalized),
                matches=exact[:5],normalized_matches=normalized[:5],closest=ranked[:5],
                excluded='The complete displayed Ben/vase story is excluded.',
                method='Closest candidates are ranked by shared distinct words divided by all distinct words in either text (Jaccard overlap). Word order and meaning are not measured. Candidate search is approximate; exact and normalized phrase checks scan every included story.')

@torch.inference_mode()
def compare(data):
    left=predict(dict(prompt=str(data.get('left','')),generated_ids=data.get('left_ids',[]),draw_index=len(data.get('left_ids',[])),seed=int(data.get('seed',42)),temperature=data.get('temperature',0),all_chances=True))
    right=predict(dict(prompt=str(data.get('right','')),generated_ids=data.get('right_ids',[]),draw_index=len(data.get('right_ids',[])),seed=int(data.get('seed',42)),temperature=data.get('temperature',0),mute=data.get('mute'),all_chances=True))
    p=left.pop('probabilities');q=right.pop('probabilities')
    candidates=sorted(set(sorted(range(len(p)),key=lambda i:p[i],reverse=True)[:6]+sorted(range(len(q)),key=lambda i:q[i],reverse=True)[:6]),key=lambda i:max(p[i],q[i]),reverse=True)
    return dict(left=left,right=right,rows=[dict(text=text([i]),left=p[i],right=q[i],difference=q[i]-p[i]) for i in candidates[:10]],
                change=sum(abs(a-b) for a,b in zip(p,q))/2)

ADAPTED=None

def adapt(data):
    """An isolated local fine-tuning copy; original model/cache is never edited."""
    global ADAPTED
    import copy,hashlib
    passage=str(data.get('passage','')).strip();mode='passage'
    question='';answer='';probe=str(data.get('probe','')).strip();steps=int(data.get('steps',0))
    if not passage or len(passage)>120000:raise ValueError('Provide manuscript text of 1–120,000 characters.')
    if not 0<=steps<=100:raise ValueError('Choose 0–100 updates per request.')
    if not probe or len(probe)>6000:raise ValueError('Use a sentence beginning up to 6,000 characters.')
    texts=[passage+'<end>']
    key=hashlib.sha256(json.dumps(texts).encode()).hexdigest()
    with LOCK:
        if data.get('reset') or ADAPTED is None or ADAPTED['key']!=key:
            m=copy.deepcopy(load(10000));m.eval()
            ADAPTED=dict(key=key,model=m,optimizer=torch.optim.AdamW(m.parameters(),lr=.0005,weight_decay=.01),step=0,
                         rows=[TOKENIZER.encode(t).ids for t in texts],history=[],seen=set())
            run=ADAPTED;row=run['rows'][0]
            run['chunks']=[row[i:i+257] for i in range(0,len(row)-1,256) if len(row[i:i+257])>1]
            run['order']=list(range(len(run['chunks'])))
            random.Random(42).shuffle(run['order'])
        run=ADAPTED;m=run['model']
        if run['step']+steps>5000:raise ValueError('This demonstration is capped at 5,000 updates. Reset to begin again.')
        @torch.no_grad()
        def error():
            m.eval();loss=[]
            selected=sorted(set(round(i*(len(run['chunks'])-1)/3) for i in range(4)))
            for i in selected:
                row=run['chunks'][i]
                loss.append(float(torch.nn.functional.cross_entropy(m(torch.tensor([row[:-1]])).logits.flatten(0,1),torch.tensor(row[1:]))))
            return sum(loss)/len(loss)
        if not run['history']:run['history'].append(dict(step=0,error=error()))
        for _ in range(steps):
            chunk_id=run['order'][run['step']%len(run['order'])]
            batch=run['chunks'][chunk_id];run['seen'].add(chunk_id);m.train();run['optimizer'].zero_grad()
            loss=torch.nn.functional.cross_entropy(m(torch.tensor([batch[:-1]])).logits.flatten(0,1),torch.tensor(batch[1:]))
            loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1.);run['optimizer'].step();run['step']+=1
            if run['step']%5==0:run['history'].append(dict(step=run['step'],error=error()))
        m.eval()
        if run['history'][-1]['step']!=run['step']:run['history'].append(dict(step=run['step'],error=error()))
        @torch.no_grad()
        def sample(model):
            base=TOKENIZER.encode(probe).ids;out=model(torch.tensor([base[-256:]])).logits[0,-1].double().softmax(-1)
            probs,indices=out.topk(6);ids=[]
            for index in range(12):
                p=model(torch.tensor([(base+ids)[-256:]])).logits[0,-1].double().softmax(-1)
                i,*_=choose(p,42,index)
                if i in [0,1]:break
                ids.append(i)
            first=TOKENIZER.encode(' '+answer).ids if answer else []
            return dict(top=[dict(text=text([int(i)]),p=float(v)) for v,i in zip(probs,indices)],generated=text(ids),
                        first_answer_piece=text(first[:1]) if first else None,first_answer_chance=float(out[first[0]]) if first else None)
        original=load(10000);baseline=sample(original);tuned=sample(m)
        difference=sum(float((a.detach()-b.detach()).abs().sum()) for a,b in zip(m.parameters(),original.parameters()))/sum(p.numel() for p in m.parameters())
        return dict(step=run['step'],mode=mode,history=run['history'],baseline=baseline,tuned=tuned,probe=probe,
                    mean_absolute_weight_change=difference,parameters=sum(p.numel() for p in m.parameters()),
                    pieces=[len(r)-1 for r in run['rows']],key=key,chunks=len(run['chunks']),chunks_seen=len(run['seen']),passes=run['step']//len(run['chunks']))

SAVED_DIR=Path(os.environ.get('SAVED_MODELS_DIR',str(DATA/'fine-tuned')))
SAVED_DIR.mkdir(parents=True,exist_ok=True)
restore_workspace(SAVED_DIR)
TUNE_JOBS={};TUNE_JOB_LOCK=threading.Lock();SAVED_MODELS={}

def saved_models():
    rows=[]
    if SAVED_DIR.exists():
        for file in SAVED_DIR.glob('*/metadata.json'):
            try:rows.append(json.loads(file.read_text()))
            except (ValueError,OSError):continue
    return sorted(rows,key=lambda r:r['created'],reverse=True)

def saved_model(model_id):
    if not re.fullmatch(r'[a-f0-9]{12}',str(model_id)):raise ValueError('Choose a saved model.')
    path=SAVED_DIR/model_id/'model.pt'
    if not path.exists():raise ValueError('Saved model not found.')
    if model_id not in SAVED_MODELS:
        saved=torch.load(path,map_location='cpu',weights_only=False);m=OurTransformer(saved['config']);m.load_state_dict(saved['model']);m.eval();SAVED_MODELS[model_id]=m
    return SAVED_MODELS[model_id]

def start_fine_tune(data):
    import uuid,datetime
    passage=str(data.get('passage','')).strip();name=str(data.get('name','My fine-tuned model')).strip()[:80] or 'My fine-tuned model'
    if len(passage)<20 or len(passage)>120000 or len(passage.encode())>204800:raise ValueError('Use UTF-8 text from 20 to 120,000 characters, up to 200 KB.')
    tokens=TOKENIZER.encode(passage+'<end>').ids
    if len(tokens)<8:raise ValueError('Provide at least eight pieces of text.')
    chunks=math.ceil((len(tokens)-1)/256);passes=max(3,math.ceil(20/chunks));target=chunks*passes
    with TUNE_JOB_LOCK:
        if any(j['state']=='training' for j in TUNE_JOBS.values()):raise ValueError('A fine-tuning job is already running. Its progress is shown below.')
        job_id=uuid.uuid4().hex[:12];job=dict(id=job_id,name=name,state='training',completed=0,total=target,passes=passes,chunks=chunks,history=[])
        TUNE_JOBS[job_id]=job
    def worker():
        import hashlib
        try:
            # One real copy, all source stretches visited on every pass.
            result=adapt(dict(passage=passage,probe='The',steps=0,reset=True))
            while result['step']<target:
                result=adapt(dict(passage=passage,probe='The',steps=min(10,target-result['step'])))
                with TUNE_JOB_LOCK:job.update(completed=result['step'],history=result['history'])
            SAVED_DIR.mkdir(parents=True,exist_ok=True);folder=SAVED_DIR/job_id;folder.mkdir()
            with LOCK:
                model=ADAPTED['model']
                payload=dict(config=model.config,model={k:v.detach().cpu().clone() for k,v in model.state_dict().items()},step=target,base='Original story model, 10,000 steps',source_sha256=hashlib.sha256(passage.encode()).hexdigest())
                temp=folder/'model.tmp';torch.save(payload,temp);temp.replace(folder/'model.pt')
            (folder/'source.txt').write_text(passage)
            meta=dict(id=job_id,name=name,created=datetime.datetime.now(datetime.timezone.utc).isoformat(),steps=target,passes=passes,chunks=chunks,pieces=len(tokens)-1,source_characters=len(passage),source_bytes=len(passage.encode()),source_sha256=payload['source_sha256'],model_bytes=(folder/'model.pt').stat().st_size,model_sha256=hashlib.sha256((folder/'model.pt').read_bytes()).hexdigest(),error_before=result['history'][0]['error'],error_after=result['history'][-1]['error'],history=result['history'])
            (folder/'metadata.json').write_text(json.dumps(meta,indent=2))
            persist_saved_model(folder)
            with TUNE_JOB_LOCK:job.update(state='saved',model=meta,completed=target)
        except Exception as e:
            with TUNE_JOB_LOCK:job.update(state='failed',error=str(e))
    threading.Thread(target=worker,daemon=True).start()
    return dict(job=job.copy())

@torch.inference_mode()
def saved_predict(data):
    prompt=str(data.get('prompt','')).strip();model_id=data.get('model_id');extra=data.get('generated_ids',[]);index=int(data.get('draw_index',0))
    if not prompt or len(prompt)>6000:raise ValueError('Enter a sentence beginning up to 6,000 characters.')
    if not isinstance(extra,list) or len(extra)>256 or any(type(i) is not int or not 0<=i<TOKENIZER.get_vocab_size() for i in extra) or not 0<=index<=256:raise ValueError('Invalid generated pieces.')
    with LOCK:
        m=load(10000) if model_id=='original' else saved_model(model_id)
        all_ids=TOKENIZER.encode(prompt).ids+extra;ids=all_ids[-256:]
        temperature=float(data.get('temperature',0));logits=m(torch.tensor([ids])).logits[0,-1]
        p,picked,draw,rank,*_=temperature_choice(logits,temperature,42,index);values,indices=p.topk(6)
        return dict(chosen=dict(id=picked,text=text([picked]),p=float(p[picked]),rank=rank+1),top=[dict(id=int(i),text=text([int(i)]),p=float(v)) for v,i in zip(values,indices)],done=picked in [0,1],temperature=temperature,index=index,draw=draw,dropped=max(0,len(all_ids)-256))

def delete_saved_model(data):
    import shutil
    model_id=str(data.get('model_id',''))
    if not re.fullmatch(r'[a-f0-9]{12}',model_id):raise ValueError('Only a saved fine-tuned version can be deleted. The original is protected.')
    with LOCK:
        folder=SAVED_DIR/model_id
        if not (folder/'metadata.json').exists():raise ValueError('Saved model not found.')
        SAVED_MODELS.pop(model_id,None)
        # An exact server-generated ID selects one folder; no client path is accepted.
        delete_persisted_model(model_id)
        shutil.rmtree(folder)
        with TUNE_JOB_LOCK:
            for job in TUNE_JOBS.values():
                if job.get('model',{}).get('id')==model_id:job['state']='deleted';job.pop('model',None)
    return dict(deleted=model_id)

@torch.inference_mode()
def guided_effect(data):
    model_id=str(data.get('model_id',''));custom=str(data.get('text','')).strip()
    if len(custom)>3000:raise ValueError('Use up to 3,000 characters for this check.')
    with LOCK:
        tuned=saved_model(model_id);original=load(10000);source=(SAVED_DIR/model_id/'source.txt').read_text()
        material=custom or source;ids=TOKENIZER.encode(material+'<end>').ids
        chunks=[ids[i:i+257] for i in range(0,len(ids)-1,256) if len(ids[i:i+257])>1]
        if not chunks:raise ValueError('Provide more text to compare.')
        selected=sorted(set(round(i*(len(chunks)-1)/3) for i in range(4)));summary=[];examples=[]
        for model in [original,tuned]:
            loss=0.;correct=0;tasks=0;rows=[]
            for ci in selected:
                row=chunks[ci];x=torch.tensor([row[:-1]]);targets=torch.tensor(row[1:]);logits=model(x).logits[0];p=logits.double().softmax(-1)
                loss+=float(torch.nn.functional.cross_entropy(logits,targets,reduction='sum'));correct+=int((logits.argmax(-1)==targets).sum());tasks+=len(targets)
                # Fixed positions, identical for both models; not selected for improvement.
                positions=sorted(set(min(n,len(targets)-1) for n in [15,63]))
                for pos in positions:
                    target=int(targets[pos]);chance=float(p[pos,target]);rank=1+int((p[pos]>p[pos,target]).sum())
                    rows.append(dict(prefix=text(row[max(0,pos-15):pos+1]),answer=text([target]),p=chance,rank=rank))
            summary.append(dict(error=loss/tasks,matched=correct,tasks=tasks));examples.append(rows)
        return dict(original=summary[0],tuned=summary[1],examples=[dict(prefix=a['prefix'],answer=a['answer'],original_p=a['p'],tuned_p=b['p'],original_rank=a['rank'],tuned_rank=b['rank']) for a,b in zip(*examples)],
                    source='supplied-check' if custom else 'training-source',source_overlap=bool(custom and normalize_words(custom) in normalize_words(source)),
                    note='Both models receive the same actual preceding pieces. This measures next-piece prediction, not freely generated sentences or scientific truth.')

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,data,code=200,kind='application/json',download=None):
        if isinstance(data,(dict,list)):data=json.dumps(data,allow_nan=False).encode()
        if isinstance(data,str):data=data.encode()
        self.send_response(code);self.send_header('Content-Type',kind);self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        if download:self.send_header('Content-Disposition',f'attachment; filename="{download}"')
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        path=self.path.split('?')[0]
        if path=='/healthz':return self.send({'status':'ok','mode':'shared-instructor-workspace'})
        if path in ['/research-report.html','/uveitis-corpus.txt','/uveitis-example.txt']:return self.send({'error':'Full-text research sources are not distributed with this application.'},404)
        if path=='/publications.json':return self.send((ROOT/'publications.json').read_text(),kind='application/json; charset=utf-8')
        if path=='/api/lab/saved-models':return self.send(saved_models())
        if path.startswith('/files/fine-tuned/'):
            parts=path.split('/')
            if len(parts)!=5 or parts[-1] not in ['model.pt','source.txt','metadata.json'] or not re.fullmatch(r'[a-f0-9]{12}',parts[3]):return self.send({'error':'Not found'},404)
            file=SAVED_DIR/parts[3]/parts[4]
            if not file.exists():return self.send({'error':'Not found'},404)
            return self.send(file.read_bytes(),kind='application/octet-stream' if file.suffix=='.pt' else 'text/plain; charset=utf-8',download=file.name)
        if path=='/api/lab/info':return self.send(info())
        if path=='/api/lab/smollm-info':return self.send(json.loads((DATA/'uveitis-model-info.json').read_text()))
        if path=='/api/lab/smollm-info':return self.send(json.loads((DATA/'uveitis-model-info.json').read_text()))
        downloads={**{f'/files/dataset-{name}.txt':(f'dataset-{name}.txt',f'dataset-{name}.txt') for name in ['all','train','validation','test']},'/files/model-empty.bin':('model-empty.bin','model-empty.bin'),
                   '/files/model-start.pt':('checkpoint-0.pt','model-start.pt'),
                   '/files/model-trained.pt':('model.pt','model-trained.pt'),
                   '/files/word-pieces.json':('tokenizer.json','word-pieces.json')}
        if path in downloads:
            file,name=downloads[path];return self.send((DATA/file).read_bytes(),kind='text/plain; charset=utf-8' if name.endswith('.txt') else 'application/octet-stream',download=name)
        files={'/uveitis-example.txt':'model/uveitis-example.txt','/uveitis-corpus.txt':'model/uveitis-corpus.txt','/uveitis-model-info.json':'model/uveitis-model-info.json','/model-inspection.json':'model/model-inspection.json','/model-contents.png':'model/model-contents.png','/':'index.html','/index.html':'index.html','/lab.js':'lab.js','/lab.css':'lab.css'}
        if path in files:
            file=ROOT/files[path];kind={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.txt':'text/plain'}[file.suffix]
            return self.send(file.read_bytes(),kind=kind+'; charset=utf-8')
        return self.send({'error':'Not found'},404)
    def do_POST(self):
        origin=self.headers.get('Origin')
        configured={o.strip().rstrip('/') for o in os.environ.get('ALLOWED_ORIGINS','').split(',') if o.strip()}
        same_host=bool(origin and urlsplit(origin).scheme in ['http','https'] and urlsplit(origin).netloc==self.headers.get('Host'))
        if origin is not None and not (origin.rstrip('/') in configured if configured else same_host):
            return self.send({'error':'Foreign origin rejected'},403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<=size<=256000:raise ValueError('Request too large.')
            data=json.loads(self.rfile.read(size) or '{}')
            if self.path=='/api/lab/smollm-predict':return self.send(smollm_predict(data))
            if self.path=='/api/lab/snapshot':return self.send(snapshot(data.get('checkpoint',0)))
            if self.path=='/api/lab/delete-saved-model':return self.send(delete_saved_model(data))
            if self.path=='/api/lab/guided-effect':return self.send(guided_effect(data))
            if self.path=='/api/lab/fine-tune-start':return self.send(start_fine_tune(data))
            if self.path=='/api/lab/fine-tune-status':
                with TUNE_JOB_LOCK:
                    job=TUNE_JOBS.get(str(data.get('job','')))
                    if job is None:raise ValueError('Training job not found.')
                    return self.send(dict(job=job.copy()))
            if self.path=='/api/lab/saved-predict':return self.send(saved_predict(data))
            if self.path=='/api/lab/adapt':raise ValueError('Use the Fine-tune & save workflow.')
            if self.path=='/api/lab/context-info':
                joined=str(data.get('context',''))+'\n'+str(data.get('question',''))
                if len(joined)>30000:raise ValueError('Use at most 30,000 characters including the question.')
                ids=TOKENIZER.encode(joined).ids
                return self.send(dict(total=len(ids),retained=min(256,len(ids)),dropped=max(0,len(ids)-256),read_text=text(ids[-256:])))
            if self.path=='/api/lab/detective':return self.send(detective(data))
            if self.path=='/api/lab/compare':return self.send(compare(data))
            if self.path=='/api/lab/practice':return self.send(practice(data.get('step',0)))
            if self.path=='/api/lab/layers':return self.send(layer_trace(data))
            if self.path=='/api/lab/lesson':return self.send(lesson())
            if self.path=='/api/lab/graph':return self.send(graph(data))
            if self.path=='/api/lab/predict':return self.send(predict(data))
            return self.send({'error':'Not found'},404)
        except (ValueError,TypeError,KeyError) as e:return self.send({'error':str(e)},400)
        except Exception as e:return self.send({'error':str(e)},500)

if __name__=='__main__':
    host=os.environ.get('HOST','0.0.0.0');port=int(os.environ.get('PORT','8080'))
    print(f'The Next Word Lab: http://{host}:{port} | shared instructor workspace',flush=True)
    ThreadingHTTPServer((host,port),Handler).serve_forever()
