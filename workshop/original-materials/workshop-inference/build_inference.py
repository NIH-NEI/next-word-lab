"""Build the Ben came across frozen-model activity and offline softmax helper.
Uses the saved 93-output scalar model verbatim; no training or model changes.
Run with bundled Python containing reportlab and pypdf. Rebuild from any cwd.
"""
from pathlib import Path
import json,math,html,zipfile
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor,white
from pypdf import PdfReader
R=Path(__file__).resolve().parent;M=json.loads((R.parent/'workshop-full-story/model-final.json').read_text());words=['Ben','came','across'];nums=[M['token_values'][w] for w in words]
def sm(x):
 e=[math.exp(a-max(x)) for a in x];return [a/sum(e) for a in e]
q=nums[-1]*M['q_weight'];keys=[v*M['k_weight'] for v in nums];scores=[q*k for k in keys];shares=sm(scores);parts=[v*p for v,p in zip(nums,shares)];h=sum(parts);candidates=M['dictionary'];logits=[h*M['output_weights'][t] for t in candidates];p=sm(logits);rank=sorted(range(len(candidates)),key=lambda i:logits[i],reverse=True);best=candidates[rank[0]]
A={'input':words,'token_values':nums,'Q':q,'K':keys,'matching_scores':scores,'attention_shares':shares,'contributions':parts,'summary':h,'all_output_scores':dict(zip(candidates,logits)),'all_output_probabilities':dict(zip(candidates,p)),'highest_score_next_piece':best,'weights_unchanged':True}
(R/'answers.json').write_text(json.dumps(A,indent=2));(R/'model-final.json').write_text(json.dumps(M,indent=2))
ink=HexColor('#1f3742');accent=HexColor('#286a7d');soft=HexColor('#eaf2f4');line=HexColor('#a1b5bd');w,H=A4
for filled,name in [(False,'ben-came-across-worksheet.pdf'),(True,'ben-came-across-instructor-key.pdf')]:
 c=canvas.Canvas(str(R/name),pagesize=A4)
 def text(x,y,s,size=10,bold=False):
  c.setFillColor(ink);c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,y,str(s))
 def rule(y):c.setStrokeColor(line);c.line(29,y,w-29,y)
 def table(y,widths,headers,data,rh=24):
  x=29;c.setFillColor(soft);c.rect(x,y-22,sum(widths),22,fill=1,stroke=0)
  for wid,title in zip(widths,headers):text(x+6,y-15,title,9,True);x+=wid
  y-=22
  for row in data:
   x=29
   for wid,value in zip(widths,row):
    c.setStrokeColor(line);c.rect(x,y-rh,wid,rh,fill=0,stroke=1);text(x+6,y-rh+10,value,10);x+=wid
   y-=rh
  return y
 def blank(value,digits=6):return f'{value:.{digits}f}' if filled else '________________'
 text(29,H-29,'TRANSFORMER-IN-PAPER | USE THE SAVED MODEL',9,True)
 text(29,H-54,'What follows “Ben came across”?',22,True)
 text(29,H-73,'Completed instructor key' if filled else 'Participant worksheet | Name: ______________________',10)
 y=H-99
 for i,t in enumerate(['1. Look up numbers','2. Match and mix','3. Score candidates','4. Select; do not train']):
  x=29+i*135;c.setFillColor(soft);c.rect(x,y-23,129,23,fill=1,stroke=0);text(x+5,y-15,t,8.5,True)
 y-=38
 text(29,y,'A. Starting numbers from the final model card',12,True);y-=19
 text(29,y,'Ben = 5; came = 3; across = 3. Shared Q weight = 1; K weight = 0.5.',10);y-=17
 text(29,y,'V copies each token number. Use capital B: “ben” is not a piece in this model.',9);y-=23
 text(29,y,'B. Calculate matching scores and mixing shares',12,True);y-=20
 text(29,y,'Q for the last piece “across” = 3 x 1 = '+('3' if filled else '________'),10);y-=16
 data=[]
 for i,token in enumerate(words):data.append([token,str(nums[i]),f'{nums[i]} x 0.5 = '+(f'{keys[i]:g}' if filled else '______'),f'Q x K = '+(f'{scores[i]:g}' if filled else '______'),blank(shares[i])])
 y=table(y,[65,50,135,140,147],['Source piece','V','Calculate K','Matching score','Mix share (fraction)'],data)
 y-=18;text(29,y,'Calculator 1: enter the three matching scores to obtain shares that add to 1.',9);y-=15
 text(29,y,'A mix share tells how much of that piece’s V enters the summary, not its next-word chance.',9);y-=18
 text(29,y,'C. Add the contributions to make the input summary',12,True);y-=20
 y=table(y,[100,290,147],['Source piece','Calculate contribution = share x V','Contribution'],[[words[i],f'share x {nums[i]}',blank(parts[i])] for i in range(3)],rh=22)
 y-=22;text(29,y,'Summary h = sum of the three contributions = '+blank(h),11,True);y-=18
 text(29,y,'D. Use output weights to score possible next pieces',12,True);y-=20
 comparison=['the','vase','amazing']
 y=table(y,[100,160,277],['Candidate','Saved output weight','Calculate score = h x output weight'],[[t,f'{M["output_weights"][t]:.6f}',blank(h*M['output_weights'][t])] for t in comparison],rh=22)
 y-=17;text(29,y,'These are three rows for hand calculation; the model has 93 possible next pieces.',9);y-=15
 text(29,y,'Calculator 2: enter h; it scores all 93 pieces and calculates their next-piece probabilities.',9);y-=18
 text(29,y,'Highest-score next piece: '+(best if filled else '________________'),11,True);y-=20
 text(29,y,'Its probability among all 93 pieces: '+(f'{100*p[rank[0]]:.3f}%' if filled else '________________'),10);y-=21
 text(29,y,'Completed beginning: Ben came across '+(best if filled else '________________')+' ...',11,True)
 rule(92)
 text(29,76,'Save nothing new: this is inference, so every model weight stays unchanged.',9,True)
 text(29,61,'Selected successful example: this input is absent from the training task list, but all its words are known.',8.5)
 text(29,47,'Current model limit: positive summaries mean “the” ranks first for every input; this is not proof of generalization.',8.1)
 text(29,32,'Use the supplied offline calculator.html and final model card. Print A4 portrait, actual size.',8.5)
 c.showPage();c.save()
# Offline calculator uses safe textContent; never interpolates user input as HTML.
css='''*{box-sizing:border-box}body{font:18px/1.6 system-ui;max-width:1000px;margin:35px auto;padding:22px;color:#203b48;background:#faf8f0}h1{line-height:1.2}section{padding:25px 0;border-top:2px solid #c0d0d5}h2{font-size:25px}textarea,input,button{font:inherit;padding:12px;border:1px solid #92acb7;border-radius:6px}textarea{width:100%;min-height:90px}button{background:#26677c;color:white;cursor:pointer;margin:10px 6px 10px 0}input{max-width:100%;width:220px}table{width:100%;border-collapse:collapse;margin:18px 0;font-size:16px}td,th{border:1px solid #a8bdc6;padding:9px;text-align:left;overflow-wrap:anywhere}aside,.note{background:#e5eff1;padding:18px;border-radius:10px}.sum{font-weight:bold;color:#20576d}details{margin-top:20px}a{color:#235e78}.error{color:#9d381b}small{font-size:15px}@media(max-width:650px){body{padding:15px}table{font-size:13px}td,th{padding:5px}}'''
js='''const sm=a=>{const max=Math.max(...a),e=a.map(x=>Math.exp(x-max)),sum=e.reduce((a,b)=>a+b,0);return {p:e.map(x=>x/sum),e,sum,max}};function table(root,headers,rows){root.textContent='';const tb=document.createElement('table'),head=document.createElement('tr');headers.forEach(t=>{const th=document.createElement('th');th.textContent=t;head.appendChild(th)});tb.appendChild(head);rows.forEach(values=>{const tr=document.createElement('tr');values.forEach(t=>{const td=document.createElement('td');td.textContent=t;tr.appendChild(td)});tb.appendChild(tr)});root.appendChild(tb)}document.querySelector('#softmax').onclick=()=>{const raw=document.querySelector('#scores').value.trim();const a=raw?raw.split(/[\\s,;]+/).map(Number):[];if(!a.length||a.length>200||a.some(x=>!Number.isFinite(x))){document.querySelector('#mix-status').textContent='Enter 1–200 finite scores separated by spaces, commas or new lines.';document.querySelector('#mix-results').textContent='';return}const r=sm(a);const labels=a.length===3?['Ben','came','across']:a.map((_,i)=>'Item '+(i+1));table(document.querySelector('#mix-results'),['Piece / item','Score','Share as fraction','Share as percent'],a.map((x,i)=>[labels[i],x,r.p[i].toFixed(6),(100*r.p[i]).toFixed(3)+'%']));document.querySelector('#mix-status').textContent='Shares total '+r.p.reduce((x,y)=>x+y,0).toFixed(6)+'. For attention, these are mixing shares, not next-word chances.';document.querySelector('#method').textContent='Subtract largest score ('+r.max+'), exponentiate each result, then divide by their sum ('+r.sum.toFixed(6)+').'};document.querySelector('#defaults').onclick=()=>{document.querySelector('#scores').value='7.5, 4.5, 4.5'};document.querySelector('#next').onclick=()=>{const raw=document.querySelector('#h').value.trim(),h=Number(raw);if(!raw||!Number.isFinite(h)||h<=0){document.querySelector('#next-status').textContent='Enter your positive numerical summary from Section C.';document.querySelector('#next-results').textContent='';return}const scores=MODEL.dictionary.map(t=>h*MODEL.output_weights[t]),r=sm(scores),rank=MODEL.dictionary.map((t,i)=>({t,z:scores[i],p:r.p[i]})).sort((a,b)=>b.z-a.z);table(document.querySelector('#next-results'),['Candidate','Score','Next-piece probability'],rank.slice(0,10).map(x=>[x.t,x.z.toFixed(6),(x.p*100).toFixed(3)+'%']));table(document.querySelector('#all-results'),['Candidate','Score','Probability'],rank.map(x=>[x.t,x.z.toFixed(6),(x.p*100).toFixed(3)+'%']));document.querySelector('#next-status').textContent='Highest score: '+rank[0].t+' · '+(100*rank[0].p).toFixed(3)+'%. All '+rank.length+' candidates were included. Weights unchanged.'};'''
page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ben came across · Offline calculation helper</title><style>'''+css+'''</style><h1>“Ben came across” · calculation helper</h1><p>Two small calculators for the participant worksheet. Runs entirely in this HTML file, including offline; it does not train or change the model.</p><p><a href="ben-came-across-worksheet.pdf">One-page worksheet</a> · <a href="ben-came-across-instructor-key.pdf">Completed key</a></p><section><h2>1 · Matching scores → mixing shares</h2><p>Enter the scores you calculated for Ben, came and across, in that order. Softmax converts them into shares that add to 1 (100%).</p><label for="scores">Scores, separated by commas or spaces</label><textarea id="scores" placeholder="Enter your three scores"></textarea><button id="softmax">Calculate shares</button><button id="defaults">Fill instructor’s scores</button><p id="mix-status" class="sum" role="status"></p><div id="mix-results"></div><details><summary>How softmax is calculated</summary><p>Shareᵢ = exp(scoreᵢ − largest score) ÷ sum of all those exponentials; subtracting the largest score keeps the calculation stable without changing the answer.</p><p id="method"></p></details><p class="note">Now multiply each share by that piece’s V and add the contributions on your worksheet.</p></section><section><h2>2 · Your summary → next-piece scores and probabilities</h2><p>Enter the summary you calculated; this helper uses the saved model weights to score all 93 possible next pieces.</p><label for="h">Your numerical summary h</label><br><input id="h" inputmode="decimal" placeholder="Your Section C answer"><button id="next">Calculate next-piece probabilities</button><p id="next-status" class="sum" role="status"></p><div id="next-results"></div><details><summary>Show all 93 candidates</summary><div id="all-results"></div></details></section><aside><b>Keep the two percentages separate:</b> Calculator 1 gives the shares used to mix input values; Calculator 2 gives the chances assigned to candidate next pieces.<p><b>Teaching limitation:</b> this positive one-number model always ranks “the” first; input changes its percentages, not its ranking. This chosen input gives a meaningful continuation without demonstrating general language ability.</p></aside><p><small>Open calculator.html directly on each participant’s computer; no account, internet or installation is needed. PDF links work when the files are kept together.</small></p><script>const MODEL='''+json.dumps(M)+';'+js+'</script></html>'
(R/'calculator.html').write_text(page)
assert all(len(PdfReader(R/n).pages)==1 for n in ['ben-came-across-worksheet.pdf','ben-came-across-instructor-key.pdf'])
assert abs(sum(shares)-1)<1e-12 and best=='the'
training=json.loads((R.parent/'workshop-full-story/training-record.json').read_text());assert not any(r['input']==words for r in training)
(R/'validation.json').write_text(json.dumps({'status':'PASS','pdf_pages':{'worksheet':1,'key':1},'stretch_not_in_tasks':True,'summary':h,'best':best,'best_probability':p[rank[0]]},indent=2))
(R/'README.txt').write_text(__doc__+'\nDistribute calculator.html and both PDFs together. Open HTML directly offline.\nCalculator1 provides softmax shares; worksheet computes summary by hand.\nCalculator2 uses summary and the fixed93-output model to compute probabilities.\nOnly top10 displayed initially; all93 are available in a details panel.\nPrinted weights are six-decimal approximations; calculator keeps full precision.\nUse Ben with uppercase B, matching the case-sensitive model dictionary.\n')
with zipfile.ZipFile(R/'participant-inference-pack.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in R.iterdir():
  if f.is_file() and f.suffix not in ['.zip','.png']:z.write(f,f.name)
print(json.dumps({'q':q,'keys':keys,'scores':scores,'shares':shares,'summary':h,'best':best,'probability':p[rank[0]]},indent=2))
