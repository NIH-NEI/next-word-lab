"""Create a one-page ranked Step3 lookup card for all93 story dictionary pieces.
Uses h=2.74 from the rounded hand activity and the existing, reproducibly seeded
full-story INITIAL weights (not the final trained model). Preserves .2/.5/-.1
for time/little/store. Score=h*weight; no softmax, probabilities or weight updates.
Run with bundled Python containing reportlab/pypdf. Any working directory.
"""
from pathlib import Path
import json,csv
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from pypdf import PdfReader
R=Path(__file__).resolve().parent;SOURCE=R/'step-3-starting-weights.json';m=json.loads(SOURCE.read_text());h=2.74
ranked=sorted([{'token':t,'initial_weight':m['output_weights'][t],'score':h*m['output_weights'][t]} for t in m['dictionary']],key=lambda x:(-x['score'],m['dictionary'].index(x['token'])))
for i,r in enumerate(ranked,1):r['rank']=i
assert len(ranked)==93 and len({r['token'] for r in ranked})==93
assert ranked[0]['token']=='little' and ranked[1]['token']=='time'
assert next(r['score'] for r in ranked if r['token']=='store')==-.274
ink=HexColor('#203b48');accent=HexColor('#286b80');pale=HexColor('#eaf2f4');muted=HexColor('#586f78');w,H=A4;c=canvas.Canvas(str(R/'step-3-all-dictionary-scores.pdf'),pagesize=A4)
def txt(x,y,s,size=9,bold=False,color=ink):
 c.setFillColor(color);c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,y,str(s))
txt(29,H-28,'TRANSFORMER-IN-PAPER | OPTIONAL INSTRUCTOR / PARTICIPANT LOOKUP KEY',8,True,accent)
txt(29,H-54,'Step 3 · All dictionary scores, ranked',21,True)
txt(29,H-75,'Input: Once upon a | hand-calculated summary h = 2.74 | before any output-weight updates',9)
txt(29,H-93,'Rule: candidate score = 2.74 x its starting output weight. Highest score appears first.',9)
txt(29,H-109,'93 pieces shown. Starting values for time, little and store match the participant cards.',9)
colw=(w-58-20)/3;top=H-139;rh=15
for col in range(3):
 x=29+col*(colw+10);c.setFillColor(pale);c.rect(x,top-5,colw,19,fill=1,stroke=0)
 txt(x+3,top,'#',8,True);txt(x+21,top,'Piece',8,True);txt(x+82,top,'Weight',8,True);txt(x+125,top,'Score',8,True)
 for i,r in enumerate(ranked[col*31:(col+1)*31]):
  y=top-22-i*rh;bold=r['token'] in ['time','little','store']
  txt(x+3,y,r['rank'],8.5,bold);txt(x+21,y,r['token'],8.6,bold);txt(x+82,y,f'{r["initial_weight"]:.6f}',8,bold);txt(x+125,y,f'{r["score"]:.6f}',8,bold)
y=top-22-31*rh-7
for i,(s,b) in enumerate([
('WHAT THESE NUMBERS MEAN',True),
('Weight: a stored starting number. Score: a temporary result for this input, not a percentage.',False),
('The extra 90 weights reuse the full-story run\'s seeded initial values; the three classroom weights stay unchanged.',False),
('Numbers are printed to six decimals; the JSON and CSV preserve full precision.',False),
('STEP 4 CAUTION',True),
('The participant cards calculate probabilities over only time, little and store.',False),
('If you include all93 candidates in softmax, you must recalculate those probabilities; do not reuse 27%,61%,12%.',False),
('This is an expanded Step3 reference, not the final trained model card and not a new training update.',False)]):
 txt(29,y-i*14,s,8.2 if not b else 9,b,accent if b else ink)
c.showPage();c.save();assert len(PdfReader(R/'step-3-all-dictionary-scores.pdf').pages)==1
(R/'step-3-all-dictionary-scores.json').write_text(json.dumps({'summary':h,'source_model':SOURCE.name,'phase':'initial weights; pre-training','rows':ranked,'probabilities_not_included':True},indent=2))
with (R/'step-3-all-dictionary-scores.csv').open('w') as f:
 out=csv.DictWriter(f,fieldnames=['rank','token','initial_weight','score']);out.writeheader();out.writerows(ranked)
print('PASS: 93 ranked scores, one PDF page; classroom scores retained.')
