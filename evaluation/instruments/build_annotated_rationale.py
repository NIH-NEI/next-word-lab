"""Typeset the supplied annotated rationale; remove 'Facilitator Key' from title.
Only duplicated/malformed pasted equation markup is normalized for print.
Answer explanations and scoring rubrics remain as supplied, without editorial revision.
Run using ReportLab/pypdf.
"""
from pathlib import Path
from html import escape
import re,json
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether,PageBreak
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader
R=Path(__file__).resolve().parent
s=(R/'annotated-rationale-source.txt').read_text().replace(' & Facilitator Key','')
s=re.sub(r'    Query \(q\).*?    Attention is', '    Query (q) x Key (k) -> Softmax shares [0.04, 0.18, 0.78] -> Weighted mixture (h = 2.74)\n\n    Attention is',s,flags=re.S)
s=re.sub(r'composite vector \(\s*h\s*h\s*\)', 'composite vector (h)',s)
s=re.sub(r'As shown on the bottom of the Bridge Sheet: More Specialist Patterns.*?Verified Facts\.', 'As shown on the bottom of the Bridge Sheet: More Specialist Patterns != Verified Facts.',s,flags=re.S)
s=re.sub(r'2\.76\s*→\s*→\s*2\.33', '2.76 -> 2.33',s)
s=re.sub(r'set to\s*0\s*0\s*\(greedy decoding\)', 'set to 0 (greedy decoding)',s)
s=re.sub(r'    Top-1 Selection=.*?    Running the identical', '    Top-1 selection = argmax(logits)\n\n    Running the identical',s,flags=re.S)
s=re.sub(r'    Softmax\(scorei.*?    An 85%', '    Softmax(score_i) = exp(score_i) / sum_j exp(score_j)\n\n    An 85%',s,flags=re.S)
s=s.replace('—',' - ').replace('–','-').replace('≠','!=').replace('⟶','->').replace('×','x')
blocks=[re.sub(r'\n\s*',' ',x.strip()) for x in re.split(r'\n\s*\n',s) if x.strip()]
# The pasted table and section transitions are separated by explicit line markers.
s=re.sub(r'\n(Section [ABC]:|Question \d+:|Task\t)',r'\n\n\1',s)
s=re.sub(r'\n(Designed for:|Audience:)',r'\n\n\1',s)
blocks=[x.strip() for x in re.split(r'\n\s*\n',s) if x.strip()]
ink=HexColor('#203b48');blue=HexColor('#286b80');pale=HexColor('#eaf2f4');rule=HexColor('#b7c8cf')
S=getSampleStyleSheet()
# Explicit construction avoids duplicate keyword defaults.
for name,size,leading,extra in [('BodyR',10.2,14.2,{}),('TitleR',20,25,{'fontName':'Helvetica-Bold'}),('SubR',11.8,16,{'textColor':blue,'spaceAfter':12}),('SectionR',13,17,{'fontName':'Helvetica-Bold','spaceBefore':15,'spaceAfter':9,'textColor':blue,'keepWithNext':True}),('QuestionR',11.5,15,{'fontName':'Helvetica-Bold','spaceBefore':12,'keepWithNext':True}),('CellR',8.7,11.5,{'spaceAfter':0})]:
 options=dict(fontName='Helvetica',fontSize=size,leading=leading,textColor=ink,spaceAfter=8);options.update(extra);S.add(ParagraphStyle(name,**options))
def P(t,style='BodyR'):
 t=escape(re.sub(r'\s+',' ',t.strip()))
 for label in ['Stem:','Key:','Distractors:','The Common Misconception:','The Counterintuitive Mechanic:','Saved weights stay frozen:','Working numbers are transient:','Mastery Criteria (Full Credit / 6 pts):','Concrete, Feasible Use (2 pts):','Independent Verification Mechanism (2 pts):','Objective Rejection Bounds (2 pts):','Fluency vs. Validity Distinction (2 pts):','Independent Evaluation Evidence (2 pts):','Error Awareness (2 pts):']:
  t=t.replace(escape(label),'<b>'+escape(label)+'</b>')
 return Paragraph(t,S[style])
flow=[];first=True;questions=[]
for block in blocks:
 if block.startswith('Participant Diagnostic Questionnaire:'):
  lines=block.splitlines();flow.append(P(lines[0],'TitleR'))
  for x in lines[1:]:flow.append(P(x,'SubR'))
 elif block.startswith('Section '):flow.append(P(block,'SectionR'))
 elif block.startswith('Question '):
  lines=block.splitlines();flow.append(P(lines[0],'QuestionR'));questions.append(int(re.search(r'Question (\d+)',lines[0]).group(1)))
  for x in lines[1:]:flow.append(P(x))
 elif block.startswith('Task\t'):
  rows=[x.split('\t') for x in block.splitlines() if x.strip()]
  assert all(len(x)==3 for x in rows),rows
  cells=[[P(x,'CellR') for x in row] for row in rows]
  table=Table(cells,colWidths=[148,88,A4[0]-72-236],repeatRows=1,hAlign='LEFT')
  table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),pale),('GRID',(0,0),(-1,-1),.45,rule),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8)]));flow.append(table);flow.append(Spacer(1,10))
 else:
  # Preserve separate stem/key/distractor lines for scanning.
  if block.startswith('Stem:'):
   flow.append(KeepTogether([P(x) for x in block.splitlines() if x.strip()]))
  else:flow.append(P(block))
# Deliberate section breaks keep related explanations together without tiny spill pages.
paged=[]
for item in flow:
 if isinstance(item,Paragraph):
  label=item.getPlainText()
  if any(label.startswith('Question '+str(n)+':') for n in [3,5,7]) or label.startswith(('Section B:','Section C:')):
   paged.append(PageBreak())
 paged.append(item)
flow=paged
def footer(c,d):
 c.setStrokeColor(rule);c.line(36,31,A4[0]-36,31);c.setFont('Helvetica',8);c.setFillColor(ink);c.drawRightString(A4[0]-36,19,str(d.page))
out=R/'questionnaire-annotated-rationale.pdf';doc=SimpleDocTemplate(str(out),pagesize=A4,leftMargin=36,rightMargin=36,topMargin=32,bottomMargin=43,title='Participant Diagnostic Questionnaire: Annotated Rationale',author='The Next Word Lab');doc.build(flow,onFirstPage=footer,onLaterPages=footer)
reader=PdfReader(out);text='\n'.join(p.extract_text() for p in reader.pages)
assert 'Facilitator Key' not in text and questions==list(range(1,13)),questions
assert all(f'Question {i}:' in text for i in range(1,13))
(R/'annotated-rationale-validation.json').write_text(json.dumps({'pages':len(reader.pages),'all_12_questions_present':True,'facilitator_key_title_removed':True,'content_policy':'Substantive supplied wording retained; malformed duplicated equation rendering normalized.'},indent=2))
print(f'PASS: {len(reader.pages)} pages; 12 question rationales; requested title phrase removed.')
