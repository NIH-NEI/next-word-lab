#!/usr/bin/env python3
"""Build the post-pilot five-card teaching release without touching pilot files.

Run from any folder with a Python containing reportlab and pypdf:
    python workshop/build/scripts/02_build_cards.py

Inputs are the preserved source snapshots in content/source-*.json and
content/source-story.txt, initially copied byte-for-byte from the original
workshop source files. The snapshots make this release portable. Outputs are nine
PDFs, matching offline HTML pages and machine-readable arithmetic/descriptions.

All results on participant cards begin blank. Cards 1-4 compute with saved
weights; only Card 5 changes the three output weights. This restricted paper
calculation teaches a shared-weight update, not a complete transformer.

Rounding is deliberately explicit: first update uses attention worksheet
fractions .04/.18/.78 and output fractions .27/.61/.12. The completed second
example retains that rounded attention mixture but uses full-precision output
softmax, exactly as the original second-example source. No hidden switch of
rounding convention is allowed within one example.
"""
from pathlib import Path
import html, json, math, re, shutil, hashlib, io
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Flowable, KeepTogether, PageBreak
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from pypdf import PdfReader, PdfWriter

from build_paths import SOURCE, ORIGINAL as PROJECT, OUTPUT as ROOT
VERSION='Transformer-in-Paper | v2.0.0'
DATE='19 November 2026'
W,H=A4; WIDTH=W-72
NAVY='#15384b'; TEAL='#247a87'; AMBER='#c56a29'; GRAY='#5a6570'; LINE='#c8d1d5'
S={
 'body':ParagraphStyle('body',fontName='Helvetica',fontSize=11.8,leading=15.4,textColor=colors.HexColor(NAVY),spaceAfter=8),
 'small':ParagraphStyle('small',fontName='Helvetica',fontSize=10.1,leading=13.2,textColor=colors.HexColor(GRAY),spaceAfter=7),
 'cell':ParagraphStyle('cell',fontName='Helvetica',fontSize=11.1,leading=14.4,textColor=colors.HexColor(NAVY)),
 'head':ParagraphStyle('head',fontName='Helvetica-Bold',fontSize=23,leading=27,textColor=colors.HexColor(NAVY),spaceAfter=10),
 'sub':ParagraphStyle('sub',fontName='Helvetica-Bold',fontSize=13,leading=17,textColor=colors.HexColor(TEAL),spaceBefore=4,spaceAfter=7),
 'label':ParagraphStyle('label',fontName='Helvetica-Bold',fontSize=9.2,leading=12,textColor=colors.HexColor(TEAL),spaceAfter=6),
 'boxhead':ParagraphStyle('boxhead',fontName='Helvetica-Bold',fontSize=10.5,leading=13.5,textColor=colors.HexColor(NAVY),spaceAfter=4),
 'boxbody':ParagraphStyle('boxbody',fontName='Helvetica',fontSize=11.3,leading=14.8,textColor=colors.HexColor(NAVY)),
 'story':ParagraphStyle('story',fontName='Times-Roman',fontSize=14,leading=20,textColor=colors.HexColor(NAVY),spaceAfter=13),
}
(SOURCE/'content').mkdir(parents=True,exist_ok=True)
SOURCE_MAP={
 SOURCE/'content/source-card-answers.json':PROJECT/'workshop-inference/first-example-cards/answers.json',
 SOURCE/'content/source-second-example-answers.json':PROJECT/'workshop-step-6/answers.json',
 SOURCE/'content/source-story.txt':PROJECT/'workshop-full-story/story.txt',
}
for snapshot,original_path in SOURCE_MAP.items():
 if not snapshot.exists():
  if not original_path.exists():raise FileNotFoundError('Restore packaged source snapshot: '+str(snapshot))
  shutil.copyfile(original_path,snapshot)
SOURCE1=SOURCE/'content/source-card-answers.json'
SOURCE2=SOURCE/'content/source-second-example-answers.json'
STORY_SOURCE=SOURCE/'content/source-story.txt'
orig=json.loads(SOURCE1.read_text()); second=json.loads(SOURCE2.read_text())
STORY=STORY_SOURCE.read_text()
A={
 'q':3,'k0':.5,'k1':1,'k2':1.5,'match0':1.5,'match1':3,'match2':4.5,
 'share0':.04,'share1':.18,'share2':.78,'mix0':.04,'mix1':.36,'mix2':2.34,'h':2.74,
 'score0':.548,'score1':1.370,'score2':-.274,
 'p0':.27,'p1':.61,'p2':.12,'percent0':'27%','percent1':'61%','percent2':'12%',
 'best':'little','sourcefavored':'No; little has the largest probability.',
 'delta0':.20002,'delta1':-.16714,'delta2':-.03288,
 'new0':.40002,'new1':.33286,'new2':-.13288,
}
assert all(abs(A[f'new{i}']-orig['updated_output_weights'][i])<1e-12 for i in range(3))
def f(k):return '{{'+k+'}}'
def text_value(k):
 v=A[k]
 if k.startswith('score'):return f'{v:.3f}'
 if k.startswith(('delta','new')):return f'{v:.5f}'
 if k.startswith(('p','share','mix')) and isinstance(v,(int,float)):return f'{v:.2f}'
 return str(v)
def resolved(t,key=False,web=False):
 def sub(m):
  k=m.group(1)
  if key:return '<b>'+html.escape(text_value(k))+'</b>'
  if web:return '<label class="answer"><span class="sr-only">'+html.escape(k)+'</span><input data-field="'+k+'" aria-label="'+html.escape(k)+' - your answer" placeholder="Your answer" autocomplete="off"></label>'
  return '____________'
 return re.sub(r'\{\{([a-zA-Z0-9]+)\}\}',sub,t)
def P(t,sty='body',key=False):return Paragraph(resolved(t,key),S[sty])
def node(kind,**kwargs):return {'kind':kind,**kwargs}
def p(t,sty='body'):return node('p',text=t,style=sty)
def box(title,body,kind='work'):return node('box',title=title,body=body,mode=kind)
def table(headers,rows,widths=None):return node('table',headers=headers,rows=rows,widths=widths)
def sub(t):return p(t,'sub')

CARDS=[
 dict(title='Start with saved model numbers',purpose='Give the text reusable numbers and identify the saved multipliers that the calculation will use.',nodes=[
 p('A <b>token</b> is one reusable text piece; each whole word is one token in this paper example.'),
 box('SAVED MODEL NUMBERS - READ, DO NOT CHANGE YET','Token numbers: <b>Once = 1; upon = 2; a = 3.</b><br/>Query weight <b>wQ = 1</b>; key weight <b>wK = 0.5</b>.<br/>Output weights: <b>time = 0.2; little = 0.5; store = -0.1.</b>','stored'),
 table(['Saved item','What it does'],[
 ['Token number','A small reusable starting pattern for a word.'],
 ['Query weight wQ','Multiplies the final input token\'s number to make the calculated query Q.'],
 ['Key weight wK','Multiplies each input token\'s number to make its calculated key K.'],
 ['Output weight','Multiplies the mixed summary to score a possible next token.']],[145,WIDTH-145]),
 p('<b>Your action:</b> cut the three input tokens and saved-model card from starting-story.pdf, page 2. Keep the saved-model card separate from your working calculations.'),
 box('TEMPORARY WORKING NUMBERS - CALCULATE LATER','A calculated query <b>Q</b> and calculated keys <b>K</b> are results, not the saved weights <b>wQ</b> and <b>wK</b>. For <b>V</b>, the value carried into the mixture, simply copy each token number.'),
 p('These starting values are chosen for easy arithmetic. A real model can start with small random values such as <b>0.012</b> or <b>-0.007</b>; training adjusts many saved numbers.'),
 p('<b>Why one number?</b> It keeps the hand calculation short. It is a design choice; the app later uses 128 numbers per token for richer patterns.','small'),
 ]),
 dict(title='Calculate attention and mix',purpose='Use the final token to calculate how much each visible token contributes to one temporary summary.',nodes=[
 box('SAVED MODEL NUMBERS - UNCHANGED','Once = <b>1</b>; upon = <b>2</b>; a = <b>3</b>; wQ = <b>1</b>; wK = <b>0.5</b>.','stored'),
 p('<b>Query Q</b> supplies the comparison number for the final token. <b>Key K</b> supplies a number for each token to compare with it.'),
 p('<b>Q for a = 3 x wQ = 3 x 1 = '+f('q')+'</b>'),
 table(['Token / copied V','Calculated key K','Matching score = Q x K'],[
 ['Once / 1','1 x 0.5 = '+f('k0'),'Q x K = '+f('match0')],
 ['upon / 2','2 x 0.5 = '+f('k1'),'Q x K = '+f('match1')],
 ['a / 3','3 x 0.5 = '+f('k2'),'Q x K = '+f('match2')],
 ],[105,190,WIDTH-295]),
 p('<b>Calculator A:</b> enter your three matching scores in token order. Copy its <b>worksheet fractions</b> below; they total 1 (100%).','small'),
 table(['Token','Mixing fraction','Multiply by V','Contribution'],[
 ['Once',f('share0'),'fraction x 1',f('mix0')],
 ['upon',f('share1'),'fraction x 2',f('mix1')],
 ['a',f('share2'),'fraction x 3',f('mix2')],
 ],[65,145,165,WIDTH-375]),
 box('TEMPORARY WORKING NUMBERS - DO NOT SAVE AS WEIGHTS','Add the contributions: <b>summary h = '+f('h')+'</b>.<br/>Mixing shares tell how much of each V enters this summary. The summary is not a probability or a new saved value for a.'),
 p('<b>Attention</b> is this input-dependent mixing. Keys come from each token; the matching scores and shares also depend on the final token\'s query.','small'),
 ]),
 dict(title='Score possible next tokens',purpose='Use the temporary summary and saved output weights to calculate three candidate scores.',nodes=[
 box('SAVED MODEL NUMBERS - UNCHANGED','Output weights: <b>time = 0.2; little = 0.5; store = -0.1.</b>','stored'),
 box('TEMPORARY WORKING NUMBER','Copy your summary from Card 2: <b>h = '+f('h')+'</b>.'),
 p('<b>Candidate score = summary h x saved output weight</b>'),
 table(['Candidate','Saved output weight','Calculate its score'],[
 ['time','0.2','h x 0.2 = '+f('score0')],
 ['little','0.5','h x 0.5 = '+f('score1')],
 ['store','-0.1','h x -0.1 = '+f('score2')],
 ],[105,155,WIDTH-260]),
 p('A <b>logit</b> is this raw preference score. It may be negative and is not yet a probability.'),
 p('Which candidate has the largest score? '+f('best')),
 sub('A separate arithmetic example'),
 p('If a different summary were <b>2</b> and a saved output weight were <b>0.3</b>, the score would be <b>2 x 0.3 = 0.6</b>.'),
 box('STILL NO SAVED WEIGHT CHANGES','Keep the three scores as working results for Card 4. Multiplying a saved weight produces a score; it does not replace that saved weight.'),
 ]),
 dict(title='Calculate probabilities; then check',purpose='Convert the three scores to next-token probabilities, then compare with the known answer.',nodes=[
 p('<b>Softmax</b> is a formula that turns scores into positive fractions totaling 1. Here the fractions describe next-token probabilities across our three candidates.'),
 p('<b>Calculator B:</b> enter your Card 3 scores in order <b>time, little, store</b>. Copy the calculator\'s worksheet percentages and fractions.'),
 table(['Candidate','Your score','Worksheet %','Fraction p'],[
 ['time',f('score0'),f('percent0'),f('p0')],
 ['little',f('score1'),f('percent1'),f('p1')],
 ['store',f('score2'),f('percent2'),f('p2')],
 ],[100,140,140,WIDTH-380]),
 box('PREDICTION COMPLETE: NO MODEL WEIGHTS HAVE CHANGED','For ordinary generation, select a next token from these probabilities and repeat with the longer input. Highest-score selection uses no random draw; sampling can choose another token.'),
 sub('Now reveal the story\'s known answer: time'),
 p('Does the current model favor that answer? '+f('sourcefavored')),
 p('Checking the known answer is useful during training: a lower probability for the answer means a larger prediction error. <b>Checking or calculating error still does not change saved weights.</b>'),
 box('STOP BEFORE CARD 5','Cards 1-4 calculated with the saved weights. The next card adds a separate training update. Use your rounded worksheet fractions there.','training'),
 p('Example conversion: 25% = 25 / 100 = 0.25. These probabilities describe the next token; they do not measure factual truth.','small'),
 ]),
 dict(title='Adjust and save output weights',purpose='Use the known answer to change the three reusable output weights for the next training example.',nodes=[
 box('TRAINING ONLY: NOW ADJUST AND SAVE OUTPUT WEIGHTS','This is the step that changes stored model numbers. It follows the forward calculation; it is not part of ordinary inference.','training'),
 p('Copy <b>h = '+f('h')+'</b>. Use <b>learning rate = 0.1</b>, the chosen multiplier controlling the size of the adjustment.'),
 p('<b>Change = 0.1 x h x (target - p)</b><br/><b>New saved weight = old saved weight + change</b>'),
 p('<b>Target</b> is <b>1</b> for the known answer time and <b>0</b> for little and store. <b>p</b> is your worksheet probability fraction from Card 4.','small'),
 table(['Candidate / old weight','Calculate change','New saved weight'],[
 ['time / 0.20','0.1 x h x (1 - p)<br/>'+f('delta0'),'0.20 + change<br/>'+f('new0')],
 ['little / 0.50','0.1 x h x (0 - p)<br/>'+f('delta1'),'0.50 + change<br/>'+f('new1')],
 ['store / -0.10','0.1 x h x (0 - p)<br/>'+f('delta2'),'-0.10 + change<br/>'+f('new2')],
 ],[145,195,WIDTH-340]),
 sub('A different example of the update rule'),
 p('With old weight <b>0.3</b>, h <b>2</b>, target <b>1</b> and p <b>0.4</b>: change = 0.1 x 2 x (1 - 0.4) = <b>0.12</b>; new weight = 0.3 + 0.12 = <b>0.42</b>.'),
 box('SAVED MODEL NUMBERS - REPLACE ONLY THE THREE OUTPUT WEIGHTS','Save your three new output weights. The next stretch starts with these latest weights. Token numbers, wQ and wK stay unchanged in this restricted paper exercise.','stored'),
 p('Do not save a model row named Once upon a. Working summaries, scores and mixing shares can be recalculated; later examples reuse the same saved weights.','small'),
 ]),
]

# Complete arithmetic belongs only in the instructor answer key.
for n in CARDS[4]['nodes']:
 if n['kind']=='table':
  n['rows_key']=[]
  for i,row in enumerate(n['rows']):
   target=1 if i==0 else 0
   n['rows_key'].append([row[0],f'0.1 x 2.74 x ({target} - {[.27,.61,.12][i]:.2f})<br/>'+f('delta'+str(i)),row[2]])

class LabeledBox(Flowable):
 def __init__(self,title,body,mode='work'):
  super().__init__();self.title=title;self.body=body;self.mode=mode
 def wrap(self,aW,aH):
  self.width=aW;self.p1=Paragraph(self.title,S['boxhead']);self.p2=Paragraph(self.body,S['boxbody']);
  self.h1=self.p1.wrap(aW-22,1000)[1];self.h2=self.p2.wrap(aW-22,1000)[1];self.height=self.h1+self.h2+25
  return self.width,self.height
 def draw(self):
  c=self.canv;col=AMBER if self.mode=='training' else NAVY if self.mode=='stored' else GRAY
  bg='#fff4e9' if self.mode=='training' else '#eef5f7' if self.mode=='stored' else '#fafbfb'
  c.saveState();c.setStrokeColor(colors.HexColor(col));c.setFillColor(colors.HexColor(bg));c.setLineWidth(1.25)
  if self.mode=='work':c.setDash(4,3)
  c.roundRect(0,0,self.width,self.height,5,fill=1,stroke=1);c.setDash()
  self.p1.drawOn(c,11,self.height-10-self.h1);self.p2.drawOn(c,11,self.height-15-self.h1-self.h2);c.restoreState()

def table_pdf(n,key):
 rows_data=n.get('rows_key',n['rows']) if key else n['rows']
 rows=[[P(str(c),'cell',key) for c in row] for row in [n['headers']]+rows_data]
 padding=6 if n.get('compact') else 8
 t=Table(rows,colWidths=n['widths'] or [WIDTH/len(n['headers'])]*len(n['headers']),hAlign='LEFT',repeatRows=1)
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eaf3f4')),('GRID',(0,0),(-1,-1),.45,colors.HexColor(LINE)),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),padding),('BOTTOMPADDING',(0,0),(-1,-1),padding)]))
 return t

def render_nodes(nodes,key=False):
 out=[]
 for n in nodes:
  if n['kind']=='p':out.append(P(n['text'],n['style'],key))
  elif n['kind']=='box':out.extend([LabeledBox(n['title'],resolved(n['body'],key),n['mode']),Spacer(1,10)])
  elif n['kind']=='table':out.extend([table_pdf(n,key),Spacer(1,10)])
 return out

def footer(c,d):
 c.saveState();c.setFillColor(colors.HexColor(GRAY));c.setFont('Helvetica',8)
 c.drawString(36,24,VERSION);c.drawRightString(W-36,24,str(d.page));c.restoreState()

def build_pdf(path,flow,pages=1):
 doc=SimpleDocTemplate(str(path),pagesize=A4,leftMargin=36,rightMargin=36,topMargin=28,bottomMargin=40,title=path.stem.replace('-',' ').title(),author='The Next Word Lab')
 doc.build(flow,onFirstPage=footer,onLaterPages=footer)
 assert len(PdfReader(path).pages)==pages,(path,len(PdfReader(path).pages))

def card_flow(i,key=False):
 c=CARDS[i]
 top=[P('TRANSFORMER-IN-PAPER / '+('COMPLETED INSTRUCTOR KEY' if key else 'PARTICIPANT CARD'),'label'),P(f'{i+1}. '+c['title'],'head'),P(c['purpose'])]
 if i<4:top.append(P('FORWARD CALCULATION: USE CURRENT WEIGHTS; DO NOT CHANGE THEM','label'))
 else:top.append(P('TRAINING UPDATE: CHANGE ONLY THE THREE OUTPUT WEIGHTS','label'))
 if i<4:top.append(P('<b>Input stretch: Once upon a</b>','small'))
 flow=top+render_nodes(c['nodes'],key)
 if key and i==4:
  flow.append(P('<b>Teacher reference:</b> this paper exercise adjusts only output weights. With a positive one-number summary, multiplying all candidate weights by that summary cannot change their ranking at a fixed checkpoint. It also has no explicit position pattern. Use the bridge and real app to show richer input-dependent calculations.','small'))
 return flow

def merge_pdf(path,parts):
 out=PdfWriter()
 page_number=0
 for pth in parts:
  for page in PdfReader(pth).pages:
   page_number+=1
   stream=io.BytesIO()
   from reportlab.pdfgen import canvas
   overlay=canvas.Canvas(stream,pagesize=A4)
   overlay.setFillColor(colors.white);overlay.rect(W-72,10,50,28,fill=1,stroke=0)
   overlay.setFillColor(colors.HexColor(GRAY));overlay.setFont('Helvetica',8)
   overlay.drawRightString(W-36,24,str(page_number));overlay.save();stream.seek(0)
   page.merge_page(PdfReader(stream).pages[0]);out.add_page(page)
 with path.open('wb') as f:out.write(f)
 assert len(PdfReader(path).pages)==len(parts)

CSS='''*{box-sizing:border-box}body{margin:0;background:#f7fafb;color:#15384b;font:18px/1.55 system-ui,sans-serif}a{color:#1b6c79;text-underline-offset:3px}header,main,footer{max-width:1050px;margin:auto;padding:24px}h1{font-size:clamp(30px,4vw,44px);line-height:1.15}h2{font-size:30px;line-height:1.2}h3{font-size:21px;color:#247a87}p{margin:0 0 16px}.eyebrow,.phase{font-size:12px;letter-spacing:.08em;font-weight:750;text-transform:uppercase;color:#247a87}.card{background:white;border:1px solid #c8d1d5;border-radius:12px;padding:28px;margin:18px 0}.box{border:2px dashed #5a6570;border-radius:7px;padding:16px;margin:20px 0;background:#fafbfb}.box.stored{border-style:solid;border-color:#15384b;background:#eef5f7}.box.training{border-style:solid;border-color:#c56a29;background:#fff4e9}.box strong.label{display:block;font-size:13px;letter-spacing:.03em;margin-bottom:8px}.box p{margin:0}.small{font-size:15px;color:#5a6570}.toolbar{position:sticky;top:0;z-index:10;background:#f7fafbf5;border-block:1px solid #c8d1d5;padding:12px;display:flex;justify-content:center;align-items:center;gap:10px;flex-wrap:wrap}.toolbar button,.toolbar a{font:inherit;padding:9px 13px;border:1px solid #247a87;border-radius:6px;background:white;color:#15384b;cursor:pointer;text-decoration:none}.toolbar button[aria-current=step]{background:#15384b;color:white}.toolbar button:disabled{opacity:.4;cursor:default}.tabs{display:flex;gap:8px}.table-wrap{overflow:auto}table{border-collapse:collapse;width:100%;margin:16px 0}th,td{border:1px solid #c8d1d5;padding:12px;text-align:left;vertical-align:middle}th{background:#eaf3f4;font-size:15px}input{font:inherit;width:100%;min-width:90px;max-width:190px;border:0;border-bottom:2px solid #5a6570;background:#fff;padding:7px 4px}.answer{display:inline-block;max-width:190px;vertical-align:middle}.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}[hidden]{display:none!important}.story{font:21px/1.7 Georgia,serif}.token-row{display:flex;gap:12px;flex-wrap:wrap}.token{border:1.5px dashed #15384b;padding:15px 28px;font-size:23px}.status{font-size:14px;color:#5a6570}.links{display:flex;gap:18px;flex-wrap:wrap}@media(max-width:650px){header,main,footer{padding:16px}.card{padding:18px}body{font-size:17px}h2{font-size:26px}th,td{padding:8px}.toolbar{position:static}}@media print{@page{size:A4;margin:12mm}body{background:white;font:11pt/1.35 Arial,sans-serif}header,.toolbar,footer,.screen-only{display:none!important}main{padding:0;max-width:none}.card,.card[hidden]{display:block!important;border:0;padding:0;margin:0;break-after:page;min-height:0}.card:last-child{break-after:auto}h2{font-size:20pt}h3{font-size:13pt}p{margin-bottom:8pt}.box{padding:8pt;margin:10pt 0}table{margin:8pt 0;font-size:10.5pt}th,td{padding:6pt}.small{font-size:9pt}input{font:10pt Arial,sans-serif;padding:3pt;min-width:55pt;max-width:115pt}.story{font-size:12pt;line-height:1.5}}
'''
def web_nodes(nodes,key=False):
 out=[]
 for n in nodes:
  if n['kind']=='p':
   tag='h3' if n['style']=='sub' else 'p';cl=' class="small"' if n['style']=='small' else ''
   out.append(f'<{tag}{cl}>'+resolved(n['text'],key,True)+f'</{tag}>')
  elif n['kind']=='box':out.append('<aside class="box '+n['mode']+'"><strong class="label">'+n['title']+'</strong><p>'+resolved(n['body'],key,True)+'</p></aside>')
  elif n['kind']=='table':
   out.append('<div class="table-wrap"><table><thead><tr>'+''.join('<th scope="col">'+str(x)+'</th>' for x in n['headers'])+'</tr></thead><tbody>')
   for row in (n.get('rows_key',n['rows']) if key else n['rows']):out.append('<tr>'+''.join('<td>'+resolved(str(x),key,True)+'</td>' for x in row)+'</tr>')
   out.append('</tbody></table></div>')
 return ''.join(out)

def html_doc(title,body,toolbar='',js=''):
 return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+html.escape(title)+'</title><style>'+CSS+'</style></head><body><header><p class="eyebrow">'+VERSION+' / '+DATE+'</p><h1>'+html.escape(title)+'</h1><p class="links"><a href="../index.html">Instructor guide</a><a href="../tools/calculators.html">Offline calculators</a></p></header>'+toolbar+'<main>'+body+'</main><footer><p>'+VERSION+'. Keep completed instructor keys separate when distributing participant pages.</p></footer><script>'+js+'</script></body></html>'

JS='''const cards=[...document.querySelectorAll('.card')];const nav=[...document.querySelectorAll('[data-go]')];let current=0,all=false;const back=document.getElementById('back'),next=document.getElementById('next'),counter=document.getElementById('position');function show(i){current=Math.max(0,Math.min(cards.length-1,i));cards.forEach((s,n)=>s.hidden=!all&&n!==current);nav.forEach((b,n)=>b.setAttribute('aria-current',n===current?'step':'false'));back.disabled=all||current===0;next.disabled=all||current===cards.length-1;counter.textContent=all?'All five cards':`${current+1} / ${cards.length}`;}back.onclick=()=>show(current-1);next.onclick=()=>show(current+1);nav.forEach(b=>b.onclick=()=>{all=false;show(Number(b.dataset.go))});document.getElementById('all').onclick=()=>{all=!all;show(current)};document.getElementById('print').onclick=()=>window.print();document.addEventListener('keydown',e=>{if(['INPUT','TEXTAREA'].includes(document.activeElement.tagName))return;if(e.key==='ArrowRight'){show(current+1)}if(e.key==='ArrowLeft'){show(current-1)}});const fields=[...document.querySelectorAll('[data-field]')];let stored={};try{stored=JSON.parse(localStorage.getItem('tip-v2-participant-cards')||'{}')}catch(e){}fields.forEach((f,n)=>{f.dataset.uid=f.dataset.field+'-'+n;f.value=stored[f.dataset.uid]||'';f.addEventListener('input',()=>{stored[f.dataset.uid]=f.value;try{localStorage.setItem('tip-v2-participant-cards',JSON.stringify(stored))}catch(e){}})});document.getElementById('clear')?.addEventListener('click',()=>{if(!confirm('Clear your entries on all five cards in this browser?'))return;fields.forEach(f=>f.value='');stored={};try{localStorage.removeItem('tip-v2-participant-cards')}catch(e){}});show(0);'''

def build_cards_html(key=False):
 body=''
 for i,c in enumerate(CARDS):
  body+='<section class="card" id="card-'+str(i+1)+'"'+(' hidden' if i else '')+'><p class="eyebrow">'+('Completed instructor key' if key else 'Participant card')+' '+str(i+1)+'</p><h2>'+str(i+1)+'. '+c['title']+'</h2><p>'+c['purpose']+'</p><p class="phase">'+('FORWARD CALCULATION: USE CURRENT WEIGHTS; DO NOT CHANGE THEM' if i<4 else 'TRAINING UPDATE: CHANGE ONLY THE THREE OUTPUT WEIGHTS')+'</p>'
  if i<4:body+='<p><b>Input stretch: Once upon a</b></p>'
  body+=web_nodes(c['nodes'],key)+'</section>'
 if key:body+='<aside class="box screen-only"><strong class="label">INSTRUCTOR BOUNDARIES</strong><p>Only output weights are trained in this paper exercise. Token numbers and query/key multipliers are held fixed. With positive one-number summaries and score = h x output weight, the highest-ranked candidate is the same for all inputs at a fixed checkpoint; no explicit position pattern is included. Use the bridge and real app for richer, input-dependent patterns. This is a restricted teaching calculation, not the complete transformer architecture.</p></aside>'
 buttons='<div class="toolbar" aria-label="Card controls"><button id="back">Previous</button><span id="position" role="status"></span><button id="next">Next</button><div class="tabs">'+''.join('<button data-go="'+str(i)+'">'+str(i+1)+'</button>' for i in range(5))+'</div><button id="all">Show / hide all</button><button id="print">Print all five</button>'+('' if key else '<button id="clear">Clear my entries</button>')+'</div>'
 return html_doc('Completed first-example cards' if key else 'Your five model-building cards',body,buttons,JS)

DESCRIPTIONS=[]
def desc(rel,title,audience,pages=None,source=None,how=None):
 d={'path':rel,'title':title,'audience':audience,'generated_by':'scripts/02_build_cards.py','source':source or ['workshop-inference/first-example-cards/build_cards.py','workshop-inference/first-example-cards/answers.json'],'how_used':how or 'Use in sequence with the first-example calculator and the instructor walkthrough.'}
 if pages is not None:d['pages']=pages
 DESCRIPTIONS.append(d)

for d in ['participant','instructor-keys']:(ROOT/d).mkdir(parents=True,exist_ok=True)
(SOURCE/'qa').mkdir(parents=True,exist_ok=True)
parts=[];keyparts=[]
for i,c in enumerate(CARDS):
 dest=ROOT/f'participant/card-{i+1}.pdf';build_pdf(dest,card_flow(i));parts.append(dest)
 keypath=SOURCE/f'qa/completed-card-{i+1}.pdf';build_pdf(keypath,card_flow(i,True));keyparts.append(keypath)
 desc(dest.relative_to(ROOT).as_posix(),f'Card {i+1}: '+c['title'],'participants',1)
merge_pdf(ROOT/'participant/cards-1-to-5.pdf',parts)
merge_pdf(ROOT/'instructor-keys/completed-cards.pdf',keyparts)
# Intermediate single key pages are QA files, not teaching deliverables.
for keypath in keyparts:keypath.unlink()
(ROOT/'participant/cards.html').write_text(build_cards_html())
(ROOT/'instructor-keys/completed-cards.html').write_text(build_cards_html(True))
desc('participant/cards-1-to-5.pdf','Five blank model-building cards','participants',5)
desc('participant/cards.html','Interactive blank model-building cards','participants',how='Step through with Previous/Next or keyboard arrows, enter your calculations, and print all five. Browser entries are stored locally; clear them before sharing a device. Correct results remain in the separate instructor key.')
desc('instructor-keys/completed-cards.pdf','Completed first-example answer key','instructors',5,how='Keep apart from participant cards; refer to each matching numbered page after participants calculate.')
desc('instructor-keys/completed-cards.html','Interactive completed first-example key','instructors',how='Reveal completed cards for debriefing; includes a teacher-only scope note below the five cards.')

# Complete story on page 1; token cut-outs and saved-model card on page 2.
story_flow=[P('TRANSFORMER-IN-PAPER / COMPLETE SOURCE STORY','label'),P('Ben and the vase','head'),P('Read the story before working with one short stretch. Our first input is Once upon a; the next token is already present in the story.'),Spacer(1,8)]
for para in STORY.strip().splitlines():
 if para.strip():story_flow.append(Paragraph(html.escape(para.strip()),S['story']))
story_flow += [Spacer(1,10),LabeledBox('OUR FIRST STRETCH','Input: <b>Once | upon | a</b><br/>The story supplies the next token: <b>time</b>.','stored'),Spacer(1,12),P('A token is one reusable text piece. For the hand activity, each word is one token. Training examples are copied from existing text; they are not all possible invented sentences.','small')]
story_flow += [PageBreak(),P('TRANSFORMER-IN-PAPER / CUT-OUTS AND SAVED MODEL','label'),P('Your physical model pieces','head'),P('Cut along the dashed outlines. Keep the three input tokens visible; use the saved-model card to hold the reusable numbers.'),Spacer(1,10)]
cut_table=Table([[P('<b>Once</b>','head'),P('<b>upon</b>','head'),P('<b>a</b>','head')]],colWidths=[WIDTH/3]*3,rowHeights=[82])
cut_table.setStyle(TableStyle([('GRID',(0,0),(-1,-1),1.2,colors.HexColor(NAVY),None,(4,3)),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),22)]))
story_flow += [cut_table,Spacer(1,28),LabeledBox('SAVED MODEL CARD - READ THESE NUMBERS; KEEP THEM FOR REUSE','Token numbers: <b>Once = 1; upon = 2; a = 3.</b><br/>Saved query weight <b>wQ = 1</b>; saved key weight <b>wK = 0.5</b>.<br/>For V, copy each token number.','stored'),Spacer(1,12)]
story_flow += render_nodes([table(['Possible next token','Given starting output weight','New output weight after Card 5'],[['time','0.2','________________'],['little','0.5','________________'],['store','-0.1','________________']],[130,180,WIDTH-310]),p('Do not write temporary Q, K, mixing shares, summary or scores into these saved-weight boxes. Cards 1-4 leave every stored number unchanged; Card 5 alone fills the new output-weight column.'),box('STARTER SHEET','Use these three token cards for the input. Keep the story\'s known answer covered until the prediction-complete banner on Card 4. The full story remains available on page 1.')])
build_pdf(ROOT/'participant/starting-story.pdf',story_flow,pages=2)
shutil.copyfile(STORY_SOURCE,ROOT/'participant/starting-story.txt')
story_html='<section class="card"><p class="eyebrow">Complete source story</p><h2>Ben and the vase</h2><div class="story">'+''.join('<p>'+html.escape(x.strip())+'</p>' for x in STORY.strip().splitlines() if x.strip())+'</div><aside class="box stored"><strong class="label">FIRST INPUT</strong><p>Once | upon | a - the story\'s next token is time.</p></aside><p class="screen-only"><a href="starting-story.pdf">Story and cut-out PDF (two pages)</a> · <a href="starting-story.txt" download>Exact source text</a> · <a href="cards.html">Begin the cards</a></p></section>'
story_html+='<section class="card"><p class="eyebrow">Starter sheet - page 2</p><h2>Your physical model pieces</h2><p>Cut the three input tokens apart. Keep the saved model card separate from working calculations.</p><div class="token-row"><div class="token">Once</div><div class="token">upon</div><div class="token">a</div></div><aside class="box stored"><strong class="label">SAVED MODEL CARD</strong><p>Once = 1; upon = 2; a = 3.<br>Query weight wQ = 1; key weight wK = 0.5.<br>For V, copy each token number.</p></aside><table><thead><tr><th>Candidate</th><th>Starting output weight</th><th>New output weight after Card 5</th></tr></thead><tbody><tr><td>time</td><td>0.2</td><td>________________</td></tr><tr><td>little</td><td>0.5</td><td>________________</td></tr><tr><td>store</td><td>-0.1</td><td>________________</td></tr></tbody></table><p>Cards 1-4 leave all stored numbers unchanged. Card 5 alone fills the new output-weight column. Keep the known next token covered until the prediction-complete banner on Card 4.</p></section>'
(ROOT/'participant/starting-story.html').write_text(html_doc('Our complete source story',story_html,'<div class="toolbar"><button onclick="window.print()">Print story</button></div>'))
for ext in ['pdf','html','txt']:desc('participant/starting-story.'+ext,'Complete Ben-and-the-vase source story','participants',2 if ext=='pdf' else None,source=['workshop-full-story/story.txt'],how='Read the complete story on page 1; page 2 supplies cut-out Once/upon/a tokens and a saved-model storage card with blank updated output weights. The TXT file preserves exact original source bytes.')

# Second completed example: latest weights carry forward; temporary work recomputed.
s=second['answers']
second_nodes=[
 p('The first update saved output weights <b>time 0.40002; little 0.33286; store -0.13288</b>. The second stretch starts from those same shared numbers.'),
 box('SECOND INPUT: THERE | WAS | A','Token numbers: <b>there = 1; was = 2; a = 3.</b> The story\'s next token is <b>little</b>. Saved query weight <b>wQ = 1</b>; key weight <b>wK = 0.5</b>.','stored'),
 table(['Forward calculation','Completed result'],[
 ['Q for a = 3 x 1','3'],['Keys K = token number x 0.5','0.5; 1; 1.5'],['Matching scores = Q x K','1.5; 3; 4.5'],['Worksheet mixing fractions','0.04; 0.18; 0.78'],['Summary h = 0.04 x 1 + 0.18 x 2 + 0.78 x 3','2.74'],
 ],[330,WIDTH-330]),
 p('<b>Still no saved-weight changes.</b> Different words give the same summary here because their assigned numbers are the same. This one-number calculation does not fully represent word order.','small'),
 table(['Candidate','Starting saved weight','Score = 2.74 x weight','Probability p'],[[name,f'{A[f"new{i}"]:.5f}',f'{s[f"logit{i}"]:.7f}',f'{s[f"prob{i}"]*100:.6f}%'] for i,name in enumerate(['time','little','store'])],[80,125,165,WIDTH-370]),
 box('NOW TRAIN: SAME UPDATE RULE; NEW KNOWN ANSWER','Use <b>new weight = old weight + 0.1 x 2.74 x (target - p)</b>.<br/>Target is now <b>1 for little</b> and <b>0 for time and store</b>.','training'),
 table(['Candidate','Weight change','New saved output weight'],[[name,f'{s[f"delta{i}"]:+.9f}',f'{s[f"new{i}"]:.9f}'] for i,name in enumerate(['time','little','store'])],[100,180,WIDTH-280]),
 p('<b>Rounding note:</b> this completed second example uses full-precision output probabilities after the same rounded attention mixture. The first paper update used rounded output fractions 0.27, 0.61, 0.12. Keep these conventions separate.','small'),
]
for n in second_nodes:
 if n['kind']=='table':n['compact']=True
second_flow=[P('TRANSFORMER-IN-PAPER / COMPLETED INSTRUCTOR EXAMPLE','label'),P('Another stretch, the same saved model','head')]+render_nodes(second_nodes)
build_pdf(ROOT/'instructor-keys/second-example.pdf',second_flow)
second_web='<section class="card"><p class="eyebrow">Completed second example</p><h2>Another stretch, the same saved model</h2>'+web_nodes(second_nodes)+'</section>'
(ROOT/'instructor-keys/second-example.html').write_text(html_doc('Completed second stretch: there was a',second_web,'<div class="toolbar"><button onclick="window.print()">Print completed example</button><a href="second-example.pdf">One-page PDF</a></div>'))
for ext in ['pdf','html']:desc('instructor-keys/second-example.'+ext,'Completed second stretch: there was a','instructors',1 if ext=='pdf' else None,source=['workshop-step-6/answers.json','workshop-step-6/step-6-instructor-key.html'],how='Distribute or show after the first stretch. Compare reuse of saved weights with fresh working calculations and the new training target little. No extra model row is created.')

answer_doc={'release':VERSION,'date':DATE,'source_hashes':{str(p.relative_to(SOURCE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [SOURCE1,SOURCE2,STORY_SOURCE]},'first_example':{'input':['Once','upon','a'],'known_next':'time','token_numbers':[1,2,3],'saved_query_weight_wQ':1,'saved_key_weight_wK':.5,'calculated_query_Q':3,'calculated_keys_K':[.5,1,1.5],'matching_scores':[1.5,3,4.5],'attention_exact':orig['attention_exact'],'attention_worksheet_fractions':[.04,.18,.78],'summary':2.74,'output_candidates':['time','little','store'],'initial_output_weights':[.2,.5,-.1],'candidate_logits':[.548,1.370,-.274],'output_probabilities_exact':orig['output_probabilities_exact'],'output_worksheet_fractions':[.27,.61,.12],'learning_rate':.1,'new_output_weights':[.40002,.33286,-.13288]},'second_example':{'input':['there','was','a'],'known_next':'little','token_numbers':[1,2,3],'summary':2.74,'probabilities_full_precision':second['probabilities'],'new_output_weights':[s[f'new{i}'] for i in range(3)],'rounding':'Rounded attention only; full precision output softmax.'},'answer_fields':A,'teaching_boundary':'Cards 1-4 calculate with current saved weights. Card 5 alone adjusts three output weights; token numbers and query/key weights are held fixed in this restricted example. No per-stretch model rows are stored.'}
(SOURCE/'content/card-answers.json').write_text(json.dumps(answer_doc,indent=2)+'\n')
(SOURCE/'content/card-file-descriptions.json').write_text(json.dumps(DESCRIPTIONS,indent=2)+'\n')
for path,original_path in SOURCE_MAP.items():
 desc(path.relative_to(SOURCE).as_posix(),'Preserved calculation/source snapshot: '+path.name,'maintainers',source=[original_path.relative_to(PROJECT).as_posix()],how='Byte-for-byte input snapshot bundled for portable script reruns; never edits the original workshop source.')
(SOURCE/'content/card-file-descriptions.json').write_text(json.dumps(DESCRIPTIONS,indent=2)+'\n')
print('PASS: 9 release PDFs; 5-page cards and key; 2-page exact story plus cut-out/model sheet; separate completed second example; 4 HTML pages. All original arithmetic preserved; source snapshots make rebuilding portable.')
