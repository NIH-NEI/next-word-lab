"""Build one-page continuation worksheet and key from the unchanged final model.
Run with ReportLab/pypdf. Uses exact softmax shares, a three-piece sliding window,
and greedy selection across all 93 outputs. No weights are updated.
"""
from pathlib import Path
import json,math
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader
R=Path(__file__).resolve().parent
M=json.loads((R/'model-final.json').read_text());tokens=['came','across','the'];v=[M['token_values'][t] for t in tokens]
def softmax(xs):
 e=[math.exp(x-max(xs)) for x in xs];return [x/sum(e) for x in e]
q=v[-1]*M['q_weight'];k=[x*M['k_weight'] for x in v];matches=[q*x for x in k];shares=softmax(matches);parts=[a*b for a,b in zip(v,shares)];h=sum(parts)
rank=sorted([(t,h*M['output_weights'][t]) for t in M['dictionary']],key=lambda x:-x[1]);probs=softmax([x[1] for x in rank]);assert rank[0][0]=='the'
S=getSampleStyleSheet();S.add(ParagraphStyle('B',fontName='Helvetica',fontSize=10.5,leading=14,textColor=HexColor('#203b48'),spaceAfter=8));S.add(ParagraphStyle('T',parent=S['B'],fontName='Helvetica-Bold',fontSize=21,leading=25,spaceAfter=12));S.add(ParagraphStyle('H',parent=S['B'],fontName='Helvetica-Bold',fontSize=12,spaceBefore=7));S.add(ParagraphStyle('C',parent=S['B'],fontSize=9,leading=12,spaceAfter=0))
def p(t,style='B'):return Paragraph(t,S[style])
def table(headers,rows,widths):
 t=Table([[p(str(x),'C') for x in row] for row in [headers]+rows],colWidths=widths)
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#eaf2f4')),('GRID',(0,0),(-1,-1),.5,HexColor('#a1b5bd')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]));return t
for filled,name in [(False,'ben-came-across-continuation-worksheet.pdf'),(True,'ben-came-across-continuation-instructor-key.pdf')]:
 def answer(x):return str(x) if filled else '____________'
 a=[p('TRANSFORMER-IN-PAPER | CONTINUE WITH THE SAVED MODEL','C'),Spacer(1,8),p('After “Ben came across the”','T'),p('Completed instructor key' if filled else 'Participant: ______________________________'),p('<b>1 · Append the selected word and move the window.</b> We already chose “the.” Keep the newest three pieces: <b>came | across | the</b>. “Ben” remains in the written text but leaves this calculation.'),p('<b>2 · Look up the same saved numbers.</b> Inference calculates a continuation; it does not update the model.'),p('Q weight = 1; K weight = 0.5; V copies each token number. Q for “the” = '+str(v[-1])+' × 1 = '+answer(f'{q:g}')),table(['Piece / V','K = V × 0.5','Match = Q × K','Mix share'],[[f'{t} / {v[i]}',answer(f'{k[i]:g}'),answer(f'{matches[i]:g}'),answer(f'{shares[i]:.6f}')] for i,t in enumerate(tokens)],[100,130,147,146]),Spacer(1,8),p('Use Calculator 1 in <b>calculator.html</b>: enter your three matching scores in this order. Its existing row labels say Ben/came/across; for this sheet read those rows as <b>came/across/the</b>. Use the fractions, not whole percentages.','C'),p('<b>3 · Mix the values.</b> Multiply each share by its V, then add.'),table(['Piece','Contribution = share × V'],[[t,answer(f'{parts[i]:.6f}')] for i,t in enumerate(tokens)],[160,363]),p('<b>New summary h = </b>'+answer(f'{h:.6f}')),p('<b>4 · Score next-word candidates with the final model card.</b> Score = new h × saved output weight. Use the final weights, not the Step 3 starting-weight reference.'),table(['Candidate','Saved final weight','New score'],[[t,f'{M["output_weights"][t]:.6f}',answer(f'{h*M["output_weights"][t]:.6f}')] for t in ['the','vase','amazing']],[100,170,253]),Spacer(1,8),p('Enter h in Calculator 2; it includes <b>all 93 candidates</b>. At temperature 0, select the highest score. The percentages describe the next-piece distribution.','C'),p('Selected next piece: <b>'+answer('the')+'</b> · probability: '+answer(f'{100*probs[0]:.3f}%')),p('Extended text: <b>Ben came across the '+answer('the')+'</b>'),p('<b>What this reveals:</b> this tiny paper rule always ranks “the” first because every summary is positive and every candidate uses score = h × weight. New input changes the percentages, but not the ranking. Repetition here is a limitation of this teaching model; the app’s transformer uses richer patterns.','C')]
 doc=SimpleDocTemplate(str(R/name),pagesize=A4,leftMargin=36,rightMargin=36,topMargin=27,bottomMargin=25);doc.build(a);assert len(PdfReader(R/name).pages)==1
(R/'continuation-answers.json').write_text(json.dumps({'input':tokens,'values':v,'Q':q,'K':k,'matches':matches,'shares':shares,'contributions':parts,'summary':h,'selected':'the','probability':probs[0],'weights_unchanged':True},indent=2))
print(json.dumps({'summary':h,'values':v,'matches':matches,'probability':probs[0]},indent=2))
