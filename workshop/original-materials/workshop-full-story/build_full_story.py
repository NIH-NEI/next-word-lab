"""Reproduce the fixed-attention scalar teaching-model training and printouts.
Run with bundled Python containing reportlab and pypdf. No downloads or app edits.
Data: exact example_story.txt from previous workspace. Tokenization matches earlier
paper tasks (case-sensitive words/contractions and individual punctuation).
Window<=3, stride1, source order, batch1, 1 pass, learning_rate=.1. Token values
and Q/K/V frozen; output weights alone receive exact softmax cross-entropy SGD.
All93 outputs present from initialization, unlike earlier three-candidate example.
Seed42; arbitrary piece scalars1..5, with classroom token overrides. Initial output
weights uniform(-.1,.1), overrides time .2, little .5, store -.1. Float64, no bias.
Attention uses exact softmax; printed earlier .04/.18/.78 shares were rounded.
"""
from pathlib import Path
import math,re,json,random,hashlib,csv,html
from collections import Counter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib.colors import HexColor,white
from pypdf import PdfReader
R=Path(__file__).resolve().parent
import os
SOURCE=Path(os.environ.get('WORKSHOP_STORY_FILE',str(R/'story.txt'))).resolve()
raw=SOURCE.read_text();tokens=re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?|[^\w\s]",raw);vocab=list(dict.fromkeys(tokens));ids={t:i for i,t in enumerate(vocab)};V=len(vocab)
rng=random.Random(42);E={t:rng.randint(1,5) for t in vocab};E.update({'Once':1,'upon':2,'a':3,'there':1,'was':2});weights=[rng.uniform(-.1,.1) for t in vocab]
for t,w in [('time',.2),('little',.5),('store',-.1)]:weights[ids[t]]=w
initial=weights.copy()
def softmax(s):
 exp=[math.exp(x-max(s)) for x in s];return [v/sum(exp) for v in exp]
def forward(pieces,w):
 nums=[E[t] for t in pieces];q=nums[-1];keys=[.5*x for x in nums];matching=[q*k for k in keys];shares=softmax(matching);h=sum(p*x for p,x in zip(shares,nums));logits=[h*x for x in w];p=softmax(logits)
 return dict(pieces=pieces,token_values=nums,query=q,keys=keys,attention_scores=matching,attention_shares=shares,summary=h,logits=logits,probabilities=p)
tasks=[dict(task=i,input=tokens[max(0,i-3):i],target=tokens[i],target_position=i+1) for i in range(1,len(tokens))]
records=[]
for t in tasks:
 f=forward(t['input'],weights);p=f['probabilities'];ti=ids[t['target']];grad=[f['summary']*(x-int(i==ti)) for i,x in enumerate(p)];before=weights.copy();weights=[w-.1*g for w,g in zip(weights,grad)]
 records.append({**t,**f,'loss':-math.log(p[ti]),'target_probability_before':p[ti],'weights_before':before,'weight_gradient':grad,'weights_after':weights.copy()})
def evaluate(w):return sum(-math.log(forward(t['input'],w)['probabilities'][ids[t['target']]]) for t in tasks)/len(tasks)
model=dict(name='Full-story scalar attention teaching model',dictionary=vocab,token_values=E,q_weight=1,k_weight=.5,value_rule='copy token number',window=3,output_weights=dict(zip(vocab,weights)),output_bias=False,trainable='output_weights only',settings={'learning_rate':.1,'passes':1,'batch_size':1,'stride':1,'updates':len(tasks),'seed':42,'task_order':'source order'},attention='softmax((last_token_value * Q_weight) * (token_value * K_weight)); weighted sum of copied token values',readout='score[token] = summary * output_weight[token]; softmax over all dictionary tokens',rounding='No intermediate rounding; printable numbers use 6 decimal places',source_sha256=hashlib.sha256(raw.encode()).hexdigest(),initialization={'piece_values':'random integers1..5 then classroom overrides','output_weights':'random uniform(-.1,.1) then time=.2/little=.5/store=-.1'},limitations=['Every token value and summary is positive, so every input has the same candidate ranking.','Fixed scalar attention without position information cannot distinguish permutations of earlier pieces with the same final token.','Unknown pieces have no stored value.','Training-text fit only; no held-out evaluation or general language capability claim.'])
(R/'model-final.json').write_text(json.dumps(model,indent=2));(R/'model-initial.json').write_text(json.dumps({**model,'output_weights':dict(zip(vocab,initial)),'settings':{**model['settings'],'passes':0,'updates':0}},indent=2));(R/'training-record.json').write_text(json.dumps(records,indent=2));(R/'story.txt').write_text(raw)
with (R/'all-tasks.csv').open('w') as f:
 out=csv.writer(f);out.writerow(['task','input','next_piece','target_position','summary','target_probability_before_update'])
 for t,z in zip(tasks,records):out.writerow([t['task'],' '.join(t['input']),t['target'],t['target_position'],z['summary'],z['target_probability_before']])
ink=HexColor('#203946');accent=HexColor('#256b7d');pale=HexColor('#eaf2f4');muted=HexColor('#526b75')
def text(c,x,y,s,size=9,bold=False,color=ink):
 c.setFillColor(color);c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,y,str(s))
def header(c,title,sub,w,h):
 text(c,26,h-29,'TRANSFORMER-IN-PAPER | FIXED ATTENTION + TRAINED OUTPUT WEIGHTS',8,True,accent);text(c,26,h-51,title,19,True);text(c,26,h-67,sub,9)
# 164 source tasks in four columns on one landscape page.
w,h=landscape(A4);c=canvas.Canvas(str(R/'all-story-stretches.pdf'),pagesize=(w,h));header(c,'Every next-piece task from our story','165 text pieces | 164 targets | up to 3 preceding pieces | stride 1 | one complete pass',w,h)
colw=(w-52-24)/4;rh=10.75;top=h-91
for col in range(4):
 x=26+col*(colw+8);c.setFillColor(pale);c.rect(x,top-5,colw,15,fill=1,stroke=0);text(c,x+3,top,'#   Visible input',8,True);text(c,x+colw-46,top,'Next piece',8,True)
 for j,t in enumerate(tasks[col*41:(col+1)*41]):
  y=top-18-j*rh;text(c,x+3,y,f"{t['task']:03}",7.7);text(c,x+23,y,' '.join(t['input']),7.7);text(c,x+colw-45,y,t['target'],7.7,True)
text(c,26,34,'Each target is the actual next piece already in the story; examples are not invented sentences.',8)
text(c,26,21,'The first two tasks use shorter inputs. Case and punctuation count as distinct pieces. These are all target positions, not all possible word combinations.',7.7)
c.showPage();c.save()
# All parameter values, three columns, one portrait page.
w,h=A4;c=canvas.Canvas(str(R/'final-model-card.pdf'),pagesize=(w,h));header(c,'The final saved model numbers','1 pass | 164 updates | 93 possible next pieces | learning rate 0.1 | output weights only adjusted',w,h)
text(c,26,h-87,'Shared constants: Q = 1; K = 0.5; V copies each token number; reading window = last 3 pieces.',8.7)
text(c,26,h-101,'Number = fixed stored token value. Weight = final learned output weight. No separate stretch rows.',8.7)
text(c,26,h-115,f'Training-text error: {evaluate(initial):.3f} before -> {evaluate(weights):.3f} after (same examples, not a test set).',8.5)
colw=(w-52-16)/3;top=h-142;rh=14
for col in range(3):
 x=26+col*(colw+8);c.setFillColor(pale);c.rect(x,top-5,colw,17,fill=1,stroke=0)
 text(c,x+3,top,'Piece',8.5,True);text(c,x+77,top,'Number',8.0,True);text(c,x+112,top,'Weight',8.5,True)
 for j,t in enumerate(vocab[col*31:(col+1)*31]):
  y=top-22-j*rh;text(c,x+3,y,t,9);text(c,x+88,y,E[t],9);text(c,x+112,y,f'{weights[ids[t]]:.6f}',8.5)
y=top-22-31*rh-5
text(c,26,y,'HOW TO USE THIS CARD WITHOUT CHANGING THE WEIGHTS',10,True,accent)
lines=['1. Choose up to 3 known pieces, keeping spelling and case as printed; find their token numbers.',
'2. Q = last token number. For each visible piece: K = 0.5 x its number; matching score = Q x K.',
'3. Softmax the matching scores into mixing shares; summary = sum(share x token number).',
'4. For each candidate: next-piece score = summary x its printed Weight.',
'5. Softmax all 93 next-piece scores for percentages, or choose the largest score directly.',
'Important: all summaries here are positive, so the same highest-weight piece always ranks first.',
'Input can change percentages, but this one-number/no-offset model cannot change the ranking.',
'This demonstrates the calculation and its limit; it is not a general-purpose English model.']
for k,line in enumerate(lines):text(c,26,y-18-k*13,line,8.4,bold=k==5)
text(c,26,24,'Print at actual size. Printed weights are rounded; model-final.json retains full precision. 9 November 2026.',7.8)
c.showPage();c.save()
# Standalone inspectable inference demo with frozen final weights; no training UI.
css='body{font:18px/1.6 system-ui;max-width:1050px;margin:35px auto;padding:20px;color:#203946;background:#fffdf7}h1{line-height:1.2}input,button{font:inherit;padding:10px}input{width:min(650px,100%)}table{border-collapse:collapse;width:100%;margin:20px 0;font-size:15px}th,td{border:1px solid #aac0c8;padding:8px;text-align:left}aside{padding:18px;background:#eaf2f4}a{color:#256b7d}'
script='''const model=MODEL;const sm=a=>{const e=a.map(x=>Math.exp(x-Math.max(...a)));const total=e.reduce((a,b)=>a+b,0);return e.map(x=>x/total)};function run(){const pieces=document.querySelector('#prompt').value.match(/[A-Za-z]+(?:'[A-Za-z]+)?|[^\\w\\s]/g)||[];const used=pieces.slice(-3);const unknown=used.filter(t=>!(t in model.token_values));const status=document.querySelector('#status');document.querySelector('#result').textContent='';if(!used.length||unknown.length){status.textContent=unknown.length?'No stored entry for: '+unknown.join(', ')+'. Choose pieces from the model card.':'Enter at least one piece.';return}const vals=used.map(t=>model.token_values[t]);const q=vals.at(-1);const shares=sm(vals.map(v=>q*.5*v));const h=shares.reduce((s,p,i)=>s+p*vals[i],0);const scores=model.dictionary.map(t=>h*model.output_weights[t]);const p=sm(scores);const ranked=model.dictionary.map((t,i)=>({t,p:p[i],s:scores[i]})).sort((a,b)=>b.s-a.s);status.textContent='Used: '+used.join(' | ')+'; summary = '+h.toFixed(6)+'. Model weights unchanged.';const table=document.createElement('table');const tr=document.createElement('tr');['Candidate','Score','Probability'].forEach(t=>{const e=document.createElement('th');e.textContent=t;tr.appendChild(e)});table.appendChild(tr);ranked.slice(0,10).forEach(r=>{const row=document.createElement('tr');[r.t,r.s.toFixed(6),(r.p*100).toFixed(3)+'%'].forEach(v=>{const td=document.createElement('td');td.textContent=v;row.appendChild(td)});table.appendChild(row)});document.querySelector('#result').appendChild(table)}document.querySelector('#run').onclick=run;run();'''
page='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Full-story paper model</title><style>'+css+'</style><h1>One story: tasks, trained numbers and a frozen-model check</h1><p><a href="all-story-stretches.pdf">One-page task sheet (landscape)</a> · <a href="final-model-card.pdf">One-page final model card (portrait)</a> · <a href="model-final.json">Full-precision model</a> · <a href="training-record.json">Every training update</a></p><aside><b>The calculation’s limit:</b> with positive summaries and score = summary × output weight, the same candidate always ranks first. Percentages can change with the input, but rankings cannot. This is a diagnostic teaching model, not useful general sentence completion.</aside><h2>Try a made-up stretch using known pieces</h2><p>Use the same spelling and case as the printed dictionary; only the last three pieces are read.</p><input id="prompt" aria-label="Your input stretch" value="Once upon a"><button id="run">Calculate without training</button><p id="status" role="status"></p><div id="result"></div><p>Shared token and Q/K numbers are fixed; only the 93 output weights were trained. Full-story training starts with all 93 candidates, so its probabilities differ from the earlier three-candidate hand calculations.</p><script>const MODEL='+json.dumps(model)+';'+script+'</script></html>'
(R/'index.html').write_text(page)
# Finite-difference and artifact checks.
first=records[0];idx=ids[first['target']];eps=1e-6;w0=first['weights_before'];up=w0.copy();down=w0.copy();up[idx]+=eps;down[idx]-=eps;fd=(-math.log(forward(first['input'],up)['probabilities'][idx])+math.log(forward(first['input'],down)['probabilities'][idx]))/(2*eps)
assert abs(fd-first['weight_gradient'][idx])<1e-7
assert len(tasks)==164 and len(vocab)==93 and len(records)==164
assert all(math.isfinite(x) for x in weights)
assert all(len(PdfReader(R/f).pages)==1 for f in ['all-story-stretches.pdf','final-model-card.pdf'])
assert all(forward(t['input'],weights)['summary']>0 for t in tasks)
best=max(range(V),key=lambda i:weights[i]);checks={'status':'PASS','tasks':164,'dictionary':93,'pdf_pages':{'all-story-stretches.pdf':1,'final-model-card.pdf':1},'mean_training_loss_before':evaluate(initial),'mean_training_loss_after':evaluate(weights),'always_top_candidate':vocab[best],'gradient_check_error':abs(fd-first['weight_gradient'][idx]),'source_sha256':model['source_sha256']}
(R/'validation.json').write_text(json.dumps(checks,indent=2));print(json.dumps(checks,indent=2))
(R/'README.txt').write_text(__doc__+'\nOpen index.html for PDFs and inference calculator.\nModel-final.json contains numerical parameters, not saved rows per stretch.\nTraining-record.json stores the full audit including temporary values; it is\nnot part of the model needed for inference. Initial model settings identify\nthe planned experiment; only final model has completed its 164 updates.\n')
