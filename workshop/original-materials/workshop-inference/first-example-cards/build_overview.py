"""Create a one-page training-only introduction and prepend it to five unchanged cards.
Reproduce with bundled Python containing reportlab and pypdf. Vector illustration
is native PDF (sharp print, no image/text generation). No worksheet edits.
"""
from pathlib import Path
import hashlib,textwrap
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor,white
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from pypdf import PdfReader,PdfWriter
R=Path(__file__).resolve().parent;source=R/'first-example-participant-cards.pdf';before=hashlib.sha256(source.read_bytes()).hexdigest();W,H=A4
ink=HexColor('#203b48');accent=HexColor('#286b80');soft=HexColor('#eaf2f4');muted=HexColor('#536e78');line=HexColor('#adc2cb');warm=HexColor('#f7eedb')
c=canvas.Canvas(str(R/'start-here-model-building.pdf'),pagesize=A4)
def text(x,y,t,size=11,bold=False,color=ink):
 c.setFillColor(color);c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,y,t)
def para(t,x,y,w,size=11,leading=15):
 p=Paragraph(t,ParagraphStyle('p',fontName='Helvetica',fontSize=size,leading=leading,textColor=ink));_,h=p.wrap(w,1000);p.drawOn(c,x,y-h);return y-h
def arrow(points):
 c.setStrokeColor(accent);c.setLineWidth(1.8);p=c.beginPath();p.moveTo(*points[0])
 for a in points[1:]:p.lineTo(*a)
 c.drawPath(p)
 x,y=points[-1];x0,y0=points[-2];dx=x-x0;dy=y-y0;L=(dx*dx+dy*dy)**.5;ux=dx/L;uy=dy/L;v=c.beginPath();v.moveTo(x,y);v.lineTo(x-7*ux+3*uy,y-7*uy-3*ux);v.lineTo(x-7*ux-3*uy,y-7*uy+3*ux);v.close();c.setFillColor(accent);c.drawPath(v,fill=1,stroke=0)
def panel(x,y,w,h,num,title,body,fill=soft):
 c.setFillColor(fill);c.setStrokeColor(line);c.roundRect(x,y,w,h,10,fill=1,stroke=1)
 c.setFillColor(accent);c.circle(x+20,y+h-22,11,fill=1,stroke=0);text(x+17,y+h-26,str(num),11,True,white)
 text(x+39,y+h-26,title,10.5,True);para(body,x+13,y+h-43,w-26,10.2,14)
text(36,H-30,'TRANSFORMER-IN-PAPER | START HERE',9,True,accent)
text(36,H-63,'Building a Generative Language Model',23,True)
y=para('You will turn one short text example into numerical calculations, check those calculations against the story, and adjust numbers that the model can reuse.',36,H-79,W-72,12,17)
y-=8
# Keep the original story area's bounds so every other element stays in place.
from html import escape
snippet = '''<b>Our story:</b> Ben finds a beautiful vase in a shop and takes it home to show his friends. Its opening gives us our first example: “Once upon a” followed by “time.”'''
old_p=Paragraph(snippet,ParagraphStyle('measure',fontName='Helvetica',fontSize=10.5,leading=14))
_,story_height=old_p.wrap(W-72,1000)
story=' '.join((R.parent.parent/'workshop-full-story/story.txt').read_text().split())
size=8.0
while True:
 story_p=Paragraph('<b>Our complete story:</b> '+escape(story),ParagraphStyle('story',fontName='Helvetica',fontSize=size,leading=size*1.15,textColor=ink))
 _,height=story_p.wrap(W-72,1000)
 if height<=story_height:break
 size-=0.1
 assert size>=4
story_p.drawOn(c,36,y-height)
y-=story_height
print(f'Complete story: {size:.1f}pt; {height:.2f}pt in unchanged {story_height:.2f}pt area.')
c.setFillColor(warm);c.roundRect(36,y-55,W-72,41,8,fill=1,stroke=0);text(49,y-39,'Our training example:  Once upon a  ->  time',14,True)
figtop=y-80;text(36,figtop,'Follow the five activity cards',14,True,accent)
# Three stages across the top; two training stages below, with an update loop.
px=36;gap=15;pw=(W-72-2*gap)/3;toprow=figtop-108;ph=86
panel(px,toprow,pw,ph,1,'Represent the text','Text pieces become numbers.<br/><b>Once | upon | a</b><br/>A piece is called a <b>token</b>.')
panel(px+pw+gap,toprow,pw,ph,2,'Mix visible values','<b>Attention</b> mixes visible piece values into one numerical summary.')
panel(px+2*(pw+gap),toprow,pw,ph,3,'Score candidates','Use stored output weights to score possible next pieces:<br/><b>time | little | store</b>')
arrow([(px+pw+2,toprow+ph/2),(px+pw+gap-2,toprow+ph/2)])
arrow([(px+2*pw+gap+2,toprow+ph/2),(px+2*(pw+gap)-2,toprow+ph/2)])
bottom=toprow-116;bw=(W-72-gap)/2
panel(36,bottom,bw,85,5,'Adjust and save','Use the error-based rule to change the output weights; these saved numbers are reused for later examples.',warm)
panel(36+bw+gap,bottom,bw,85,4,'Check the known answer','Turn scores into probabilities, then compare with <b>time</b>, the next piece already written in the story.')
arrow([(px+2*(pw+gap)+pw/2,toprow-2),(px+2*(pw+gap)+pw/2,bottom+87)])
arrow([(36+bw+gap-2,bottom+42),(36+bw+2,bottom+42)])
# Feedback route clearly goes to output scoring, since other parameters frozen.
route=bottom-20;right=W-22
arrow([(36+bw/2,bottom-2),(36+bw/2,route),(right,route),(right,toprow+ph/2),(W-36,toprow+ph/2)])
text(36+bw/2+10,route+4,'Updated output weights feed the next scoring calculation',8.5,color=accent)
y=route-33
text(36,y,'Why these names?',14,True,accent);y-=14
leftw=(W-86)/2
c.setFillColor(soft);c.roundRect(36,y-100,leftw,94,8,fill=1,stroke=0);c.roundRect(50+leftw,y-100,leftw,94,8,fill=1,stroke=0)
para('<b>Neural network</b><br/>Connected numerical calculations use adjustable <b>weights</b>, like connection strengths; training changes weights to improve the results.',48,y-18,leftw-24,10.7,14.8)
para('<b>Transformer-inspired</b><br/>Attention mixes information from visible text pieces into a summary, a core transformer idea; our paper model is deliberately much smaller.',62+leftw,y-18,leftw-24,10.7,14.8)
y-=120
text(36,y,'What changes, and what do you keep?',14,True,accent);y-=12
y=para('<b>Save:</b> the updated output weights, alongside the token numbers and shared calculation weights. In this exercise, only output weights change; the other starting numbers stay fixed.',36,y,W-72,11,15)
y-=9
y=para('<b>Working results:</b> attention shares, the input summary and candidate scores belong to this calculation; they are not new saved weights or a model row for the stretch.',36,y,W-72,11,15)
y-=12
c.setFillColor(warm);c.roundRect(36,y-50,W-72,48,8,fill=1,stroke=0)
para('<b>Today’s finish line:</b> one training update using the known answer. Repeating the process across more examples gradually adjusts shared numbers; you are not generating a new sentence in this activity.',48,y-12,W-96,10.8,14.6)
c.setStrokeColor(line);c.line(36,43,W-36,43);text(36,29,'Use the five cards and first-example-calculator.html; copy calculated results into the worksheet blanks.',8.5)
c.showPage();c.save();assert len(PdfReader(R/'start-here-model-building.pdf').pages)==1
writer=PdfWriter();writer.append(str(R/'start-here-model-building.pdf'));writer.append(str(source))
with (R/'first-example-with-introduction.pdf').open('wb') as f:writer.write(f)
assert len(PdfReader(R/'first-example-with-introduction.pdf').pages)==6
assert hashlib.sha256(source.read_bytes()).hexdigest()==before
print('PASS: 1-page introduction; 6-page combined pack; original five cards unchanged.')
