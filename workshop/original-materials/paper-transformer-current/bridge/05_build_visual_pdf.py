"""Create a one-page landscape visual bridge from verified local recordings.
Run with ReportLab/pypdf. Values come from tiny-recordings.json and
larger-recordings.json; the paper column follows the agreed rounded exercise.
"""
from pathlib import Path
import json
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4,landscape
from reportlab.lib.colors import HexColor,white
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from pypdf import PdfReader
R=Path(__file__).resolve().parent;T=json.loads((R/'tiny-recordings.json').read_text());L=json.loads((R/'larger-recordings.json').read_text());t=T['checkpoints']['10000'][0];l=L['cases'][0]
W,H=landscape(A4);out=R/'paper-to-transformer-visual-bridge.pdf';c=canvas.Canvas(str(out),pagesize=(W,H));ink=HexColor('#26343d');blue=HexColor('#286b80');orange=HexColor('#b36539');muted=HexColor('#5d686d');line=HexColor('#d6d9d7');cream=HexColor('#fffaf1');soft=HexColor('#edf3f5')
c.setFillColor(cream);c.rect(0,0,W,H,fill=1,stroke=0)
def text(x,y,s,size=10,bold=False,col=ink):
 c.setFillColor(col);c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,y,s)
def para(s,x,y,w,size=9,leading=12):
 p=Paragraph(s,ParagraphStyle('b',fontName='Helvetica',fontSize=size,leading=leading,textColor=ink));_,h=p.wrap(w,1000);p.drawOn(c,x,y-h);return y-h
text(22,H-28,'FROM PAPER ARITHMETIC TO REAL TRANSFORMERS',20,True,blue)
text(22,H-45,'Same idea: turn text into numbers, mix earlier clues, score the next piece. More flexible numerical patterns.',10)
c.setFillColor(soft);c.roundRect(22,H-88,W-44,32,5,fill=1,stroke=0)
para('<b>SAVED WEIGHTS</b> are reusable numbers changed during training. <b>WORKING NUMBERS</b> are calculated for this input: attention shares, summaries and scores. During generation, weights stay fixed; working numbers may be cached and reused.',31,H-62,W-62,9,11)
gap=10;cw=(W-44-gap*2)/3;xs=[22+i*(cw+gap) for i in range(3)];top=H-99;bh=127
for x,title,n in zip(xs,['PAPER EXERCISE','OUR TINY TRANSFORMER','SMOLLM2-360M BASE'],['1','128','960']):
 c.setFillColor(white);c.setStrokeColor(line);c.roundRect(x,top-bh,cw,bh,6,fill=1,stroke=1);text(x+10,top-16,title,10,True,blue);text(x+10,top-48,n,28,True);text(x+74,top-43,'numbers per text piece' if n!='1' else 'number per text piece',9,True)
para('<b>Once = 1 &nbsp; upon = 2 &nbsp; a = 3</b><br/>Chosen for easy arithmetic.<br/><br/>A token is a reusable text piece.<br/>Its ID is a name tag, not its meaning.',xs[0]+10,top-63,cw-20,9.5,13)
for x,case,width in [(xs[1],t,128),(xs[2],l,960)]:
 text(x+10,top-62,f'Piece “ a” | ID {case["ids"][-1]} | first 8 of {width} values',8.5)
 vals=case['embeddings'][-1][:8];cell=(cw-27)/4
 for i,v in enumerate(vals):
  xx=x+10+(i%4)*(cell+2);yy=top-88-(i//4)*21
  c.setFillColor(HexColor('#d5e6ee') if v>=0 else HexColor('#efd7c7'));c.roundRect(xx,yy,cell,18,3,fill=1,stroke=0);text(xx+4,yy+6,f'{v:+.4f}',8)
text(22,top-bh-16,'Blue cells: positive values. Orange cells: negative values. These are learned coordinates, not probabilities.',8.5,col=muted)
y=top-bh-27;labelw=101;col=(W-44-labelw)/3
rows=[
('Word order','No explicit position pattern. Reading window: 3 pieces in this exercise.','Adds a learned position pattern to each piece. Reading window: 256 pieces.','Rotates query/key patterns by position (RoPE). Native window: 8,192 pieces; app: 256.'),
('Mix and refine','1 attention mix combines 1 number per visible piece. Result: 1-number summary h = 2.74.','4 layers in sequence; 4 parallel heads/layer. Each head mixes 32 numbers; joined result: 128 numbers.','32 layers in sequence; 15 parallel query heads/layer. Each head mixes 64 numbers; joined: 960. Shared K/V: 5 heads.'),
('Score candidates','1-number summary scores 3 candidates. Scores: time 0.548; little 1.370; store -0.274.','128-number final pattern scores 2,048 candidates, using their saved patterns.','960-number final pattern scores 49,152 candidates, using their saved patterns.'),
('Next-piece chances','Softmax gives 3 probabilities: time 27%, little 61%, store 12% (rounded).','Softmax gives 2,048 probabilities. “Once upon a” → time: 99.07%.','Softmax gives 49,152 probabilities. “Once upon a” → time: 92.24%.'),
('Saved model','Only 3 output weights are adjusted: 0.40002, 0.33286, -0.13288. Other numbers stay fixed.','1,088,256 model numbers are adjusted during original training. They stay fixed during generation.','361,821,120 base numbers stay fixed during adapter tuning; 8,683,520 adapter numbers are adjusted.')]

headerh=21;rh=40
c.setFillColor(blue);c.rect(22,y-headerh,W-44,headerh,fill=1,stroke=0)
for xx,title in [(28,'WHAT CHANGES?')]+[(22+labelw+i*col+7,title) for i,title in enumerate(['Paper','Tiny transformer','Larger transformer'])]:text(xx,y-14,title,9,True,white)
y-=headerh
for j,(label,*cells) in enumerate(rows):
 c.setFillColor(white if j%2==0 else soft);c.rect(22,y-rh,W-44,rh,fill=1,stroke=0);text(28,y-15,label,9,True)
 for i,s in enumerate(cells):para(s,22+labelw+i*col+7,y-6,col-14,8.4,10.5)
 c.setStrokeColor(line);c.line(22,y-rh,W-22,y-rh);y-=rh
# Two visual take-home panels.
y-=10;bw=(W-54)/2;bottom=34;hh=y-bottom
for x in [22,32+bw]:c.setFillColor(white);c.setStrokeColor(line);c.roundRect(x,bottom,bw,hh,5,fill=1,stroke=1)
text(32,y-16,'WHY THE INPUT CAN CHANGE THE NEXT WORD',9.5,True,blue)
para('<b>Paper limit:</b> a positive h multiplies every output weight, so the candidate order stays the same.<br/><b>Real model:</b> many numbers, attention and further processing change the final pattern with the input.',32,y-23,bw-20,8.6,11)
# Actual context-sensitive choices recorded from tiny model.
text(42+bw,y-16,'MORE SPECIALIST PATTERNS ≠ VERIFIED FACTS',9.5,True,blue)
a=L['metrics']['original']['test']['cross_entropy_nats'];b=L['metrics']['uveitis']['test']['cross_entropy_nats']
para(f'Uveitis test prediction error: <b>{a:.2f} → {b:.2f}</b> after adaptation (lower is better). This measures next-piece prediction, not scientific truth.<br/><b>Selection:</b> temperature 0 picks the highest score; above 0, a seeded draw can select another candidate.',42+bw,y-23,bw-20,8.6,11)
text(22,20,'Measured examples: “Once upon a”; tiny checkpoint 10,000; SmolLM2 base. Paper probabilities use the three-candidate classroom exercise.',7.5,col=muted)
c.linkURL('index.html',(22,8,W-22,29),relative=1);c.showPage();c.save();assert len(PdfReader(out).pages)==1
print(out)
