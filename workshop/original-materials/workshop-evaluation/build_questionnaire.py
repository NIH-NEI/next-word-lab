"""Typeset the supplied revised questionnaire verbatim into two A4 pages.
Question/answer wording is preserved. User-requested changes remove topical
headings and scoring notes, use neutral titles and add tick/circle instructions.
Run with ReportLab and pypdf. The previous questionnaire is archived separately.
"""
from pathlib import Path
import re,json,hashlib
from html import escape
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.colors import HexColor
from pypdf import PdfReader
R=Path(__file__).resolve().parent
source=(R/'revised-questionnaire-source.txt').read_text()
lines=[s.strip() for s in source.splitlines() if s.strip()]
anonymous1=lines[0];anonymous2='Anonymous 6-digit Code: ____________ (Enter the same code from page 1.)'
instructions=lines[1]
questions={}
for n in range(1,13):
 stem=next(s for s in lines if s.startswith(f'{n}. '))
 idx=lines.index(stem);options=[]
 if n<=9:
  for s in lines[idx+1:]:
   if re.match(r'^[A-E]\. ',s):options.append(s)
   else:break
  assert len(options)==5,(n,options)
 questions[n]=(stem,options)
matrix_header=next(s for s in lines if s.startswith('Laboratory Task\t')).split('\t')
matrix_rows=[s.split('\t') for s in lines if re.match(r'^(i|ii|iii|iv)\. ',s)]
W,H=A4;ink=HexColor('#203b48');accent=HexColor('#25647b');rule=HexColor('#a6bac5')
c=canvas.Canvas(str(R/'workshop-questionnaire.pdf'),pagesize=A4)
blocks=[]
NOTICE='Voluntary Participation Notice: This questionnaire is an anonymous evaluation designed to measure the educational effectiveness of this workshop. Participation is completely voluntary, and choosing not to participate or leaving questions blank will have no effect on your employment, training, or standing at NIH. Completing and returning this sheet indicates your consent for your anonymized responses to be included in aggregate educational analyses and publications.'
def paragraph(text,x,y,w,size=9,bold=False,leading=None,draw=True):
 style=ParagraphStyle('p',fontName='Helvetica-Bold' if bold else 'Helvetica',fontSize=size,leading=leading or size*1.2,textColor=ink)
 p=Paragraph(escape(text),style);_,height=p.wrap(w,2000)
 if draw:p.drawOn(c,x,y-height);blocks.append(text)
 return y-height
def heading(title,anon,top=H-24):
 y=paragraph('Hands-on workshop on building, understanding and using LLMs',30,top,W-60,9.5)
 y=paragraph(title,30,y-10,W-60,15.5,True,19)
 y=paragraph(anon,30,y-9,W-60,8.8)
 return y-12
notice_style=ParagraphStyle('notice',fontName='Helvetica',fontSize=9,leading=12,textColor=ink)
notice=Paragraph(escape(NOTICE).replace('Voluntary Participation Notice:', '<b>Voluntary Participation Notice:</b>'),notice_style)
_,notice_height=notice.wrap(W-60,2000)
notice.drawOn(c,30,H-24-notice_height)
y=heading('Questionnaire',anonymous1,top=H-24-notice_height-16)
y=paragraph(instructions,30,y,W-60,9,True)-16
cw=(W-76)/2
for col in range(2):
 cy=y;x=30+col*(cw+16)
 for n in range(1+col*4,5+col*4):
  stem,opts=questions[n]
  cy=paragraph(stem,x,cy,cw,9.1,True)-5
  for op in opts:cy=paragraph(op,x+3,cy,cw-3,8.65)-3
  cy-=12
 assert cy>45,('Page1 overflow',cy)
paragraph('1',W/2-3,22,12,8)
c.showPage()
y=heading('Questionnaire',anonymous2)
y=paragraph('Circle ONE answer for question 9. E = Not sure.',30,y,W-60,9,True)-12

stem,opts=questions[9];y=paragraph(stem,30,y,W-60,9.2,True)-4
for op in opts:y=paragraph(op,33,y,W-63,9)-2
y-=8

y=paragraph(questions[10][0],30,y,W-60,9.1,True)-5
y=paragraph('Tick ONE appropriate box (A–C) in each row. C = Not sure.',30,y,W-60,8.8)-7
table_style=ParagraphStyle('t',fontName='Helvetica',fontSize=8,leading=10,textColor=ink)
cells=[[Paragraph(escape(s),table_style) for s in row] for row in [matrix_header]+matrix_rows]
table=Table(cells,colWidths=[205,129,129,W-60-463],hAlign='LEFT')
table.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),HexColor('#e9f1f5')),('GRID',(0,0),(-1,-1),.45,rule),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
_,height=table.wrap(W-60,1500);table.drawOn(c,30,y-height);y-=height+6
for row in [matrix_header]+matrix_rows:blocks.extend(row)
y-=10

# Measure text first; use the remaining room for equal lined response areas.
fixed=0
for n in [11,12]:
 for text,size,bold in [(questions[n][0],9.4,True)]:
  fixed+=-paragraph(text,0,0,W-60,size,bold,draw=False)
fixed+=40
line_space=(y-38-fixed)/2
assert line_space>=44,('Insufficient writing space',line_space)
count=max(3,int(line_space//17))
for n in [11,12]:
 y=paragraph(questions[n][0],30,y,W-60,9.4,True)-12
 for _ in range(count):
  c.setStrokeColor(rule);c.setLineWidth(.45);c.line(30,y,W-30,y);y-=17
 y-=14
assert y>25,('Page2 overflow',y)
paragraph('2',W/2-3,22,12,8)
c.save()
reader=PdfReader(R/'workshop-questionnaire.pdf')
assert len(reader.pages)==2
text=' '.join(p.extract_text() for p in reader.pages)
norm=lambda s:re.sub(r'\s+','',s)
# Check each source paragraph or table cell, ignoring layout-only whitespace.
for s in lines:
 if s==instructions:continue
 for item in s.split('\t'):
  assert norm(item) in norm(text),f'Missing or changed source text: {item}'
result={'pages':2,'questions':12,'question_and_answer_wording_verified':True,'source_sha256':hashlib.sha256((R/'revised-questionnaire-source.txt').read_bytes()).hexdigest(),'written_lines_per_question':count,'page2_bottom_y':y,'scoring_key_and_rubrics':'excluded from participant copy','version_date':'2026-11-11'}
assert norm(NOTICE) in norm(reader.pages[0].extract_text())
assert reader.pages[0].extract_text().startswith('Voluntary Participation Notice:')
assert all(x not in text for x in ['(Correct)','Scoring Key','Section A:','Section B:','Section C:'])
(R/'revised-questionnaire-validation.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
