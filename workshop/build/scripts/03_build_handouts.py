#!/usr/bin/env python3
"""Build five teaching handouts from bundled content/scientific-examples.json.

Run via workshop/build/build_all.py or set WORKSHOP_OUTPUT_DIR for this script.
The scientific example retains its recorded model-output and corpus-search
provenance. The source article corpus is not distributed or searched again.
This build performs no training/inference and changes no original materials.
"""
from pathlib import Path
import hashlib, html, json, re, unicodedata
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader

from build_paths import SOURCE, ORIGINAL as ROOT, OUTPUT as KIT
OUT = KIT / 'handouts'
CONTENT = SOURCE / 'content'
OUT.mkdir(parents=True, exist_ok=True)
CONTENT.mkdir(parents=True, exist_ok=True)
font_pairs = [
    (Path('/System/Library/Fonts/Supplemental/Arial.ttf'), Path('/System/Library/Fonts/Supplemental/Arial Bold.ttf')),
    (Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')),
]
for regular, bold in font_pairs:
    if regular.exists() and bold.exists():
        pdfmetrics.registerFont(TTFont('Guide', str(regular)))
        pdfmetrics.registerFont(TTFont('GuideBold', str(bold)))
        break
else:
    from reportlab.pdfbase.pdfmetrics import Font
    pdfmetrics.registerFont(Font('Guide', 'Helvetica', 'WinAnsiEncoding'))
    pdfmetrics.registerFont(Font('GuideBold', 'Helvetica-Bold', 'WinAnsiEncoding'))
W,H=A4
INK=colors.HexColor('#15384b'); TEAL=colors.HexColor('#247a87'); ORANGE=colors.HexColor('#c56a29')
PALE=colors.HexColor('#edf5f5'); CREAM=colors.HexColor('#fff3e7'); LINE=colors.HexColor('#c7d6dc')
VERSION='v2.0.0 / 19 November 2026'
DATE='19 November 2026'


def norm(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC',s).casefold()).strip()

# Preserve measured provenance; source article full text is deliberately absent.
saved_provenance=CONTENT/'scientific-examples.json'
provenance=json.loads(saved_provenance.read_text())
example=provenance['uveitis_example'];sentence=example['complete_sentence']
record={'prompt':example['prompt']}
records={'temperature':example['temperature'],'new_pieces':example['recorded_generated_pieces']}
found=example['normalized_exact_sentence_match_found']
assert sentence==example['prompt']+example['generated_continuation']
assert len(example['record_sha256'])==64 and len(example['corpus_sha256'])==64
assert example['corpus_publications']==14 and not found
print('Using packaged scientific-example provenance; no source corpus search or new inference is performed.')


def wrap(text,width,font='Guide',size=12):
    lines=[]
    for para in text.split('\n'):
        words=para.split(); line=''
        for word in words:
            trial=(line+' '+word).strip()
            if pdfmetrics.stringWidth(trial,font,size)>width and line:
                lines.append(line);line=word
            else: line=trial
        lines.append(line)
    return lines

class Sheet:
    def __init__(self,path):
        self.c=canvas.Canvas(str(path),pagesize=A4)
        self.c.setTitle(path.stem.replace('-',' ').title())
        self.c.setAuthor('The Next Word Lab teaching package')
        self.n=0;self.y=0
    def page(self,title,subtitle):
        if self.n:self.finish_page();self.c.showPage()
        self.n+=1
        c=self.c;c.setFillColor(INK);c.rect(0,H-13,W,13,fill=1,stroke=0)
        c.setFillColor(TEAL);c.setFont('GuideBold',10);c.drawString(36,H-38,'TRANSFORMER-IN-PAPER / INSTRUCTOR GUIDE')
        self.y=H-69
        self.text(title,23,'GuideBold',INK,leading=26)
        self.y-=3;self.text(subtitle,11.5,'Guide',INK,leading=15)
        self.y-=15
    def finish_page(self):
        assert self.y>=42,(self.n,self.y)
        c=self.c;c.setStrokeColor(LINE);c.line(36,33,W-36,33)
        c.setFillColor(INK);c.setFont('Guide',8);c.drawString(36,21,VERSION)
        c.drawRightString(W-36,21,str(self.n))
    def text(self,t,size=12,font='Guide',color=INK,width=None,x=36,leading=None):
        width=width or W-72;leading=leading or size*1.35
        self.c.setFillColor(color);self.c.setFont(font,size)
        for line in wrap(t,width,font,size):
            self.c.drawString(x,self.y,line);self.y-=leading
    def heading(self,t):
        self.y-=5;self.text(t,14,'GuideBold',TEAL,leading=18);self.y-=4
    def para(self,t,size=12):
        self.text(t,size);self.y-=9
    def box(self,label,body,tone='saved',size=12):
        bg=PALE if tone=='saved' else CREAM
        lines=wrap(body,W-100,'Guide',size)
        height=38+len(lines)*size*1.3
        c=self.c;c.setFillColor(bg);c.setStrokeColor(TEAL if tone=='saved' else ORANGE)
        if tone=='working':c.setDash(4,3)
        c.roundRect(36,self.y-height,W-72,height,7,fill=1,stroke=1);c.setDash()
        c.setFillColor(TEAL if tone=='saved' else ORANGE);c.setFont('GuideBold',10)
        c.drawString(49,self.y-17,label)
        yy=self.y-36;c.setFillColor(INK);c.setFont('Guide',size)
        for line in lines:c.drawString(49,yy,line);yy-=size*1.3
        self.y-=height+11
    def table(self,headers,rows,widths,size=10.8):
        x=36;y=self.y;c=self.c;lead=size*1.28
        for idx,row in enumerate([headers]+rows):
            font='GuideBold' if idx==0 else 'Guide'
            ls=[wrap(str(t),w-14,font,size) for t,w in zip(row,widths)]
            hh=max(len(a) for a in ls)*lead+15
            xx=x
            for a,w in zip(ls,widths):
                c.setFillColor(INK if idx==0 else (PALE if idx%2 else colors.white));c.setStrokeColor(LINE)
                c.rect(xx,y-hh,w,hh,fill=1,stroke=1)
                c.setFillColor(colors.white if idx==0 else INK);c.setFont(font,size)
                yy=y-11-size*.2
                for l in a:c.drawString(xx+7,yy,l);yy-=lead
                xx+=w
            y-=hh
        self.y=y-12
    def save(self):self.finish_page();self.c.save()


def make_bridge(path):
 s=Sheet(path)
 s.page('Saved numbers. Fresh calculations.','The same saved model can produce different working numbers for different inputs.')
 s.box('SAVED MODEL NUMBERS - SOLID BORDER','Training can adjust these numbers. Ordinary generation reads them without changing them.')
 s.box('TEMPORARY WORKING NUMBERS - DASHED BORDER','The current input produces keys, matching scores, mixing shares, summaries and next-piece scores. These are calculation results.','working')
 s.heading('A key weight is different from a calculated key value')
 s.para('A token is a reusable text piece, such as "upon". In our paper exercise, a saved key weight of 0.5 multiplies each token\'s number.',11.5)
 s.table(['Input token','Token number','Saved key weight wK','Calculated key value K'],[['Once','1','0.5','1 x 0.5 = 0.5'],['upon','2','0.5','2 x 0.5 = 1'],['a','3','0.5','3 x 0.5 = 1.5']],[110,110,145,W-72-365])
 s.para('Q means query: a calculated matching request. K means key: calculated information to compare with Q. The final token\'s Q is compared with each visible token\'s K to calculate matching scores and mixing shares.',11.5)
 s.heading('One calculation, then a choice')
 s.table(['Read saved numbers','Calculate fresh numbers','Select next piece'],[['Token numbers + wQ / wK + output weights','Keys -> matching scores -> mixing shares -> summary -> output scores -> probabilities','Highest score, or a draw using the probabilities']],[158,218,W-72-376],10.6)
 s.para('The paper summary 2.74 is a calculated mixture, not a probability and not a saved model weight. It uses prepared rounded shares: 4%, 18%, 78%.',11.5)
 s.page('From paper to the app','Compare the same features across our three teaching scales.')
 s.table(['Feature','Paper exercise','Tiny story model','SmolLM2-360M'],[
 ['Number pattern per piece','1 number','128 numbers','960 numbers'],
 ['Layers / heads','1 simplified attention mix','4 layers; 4 heads per layer; 32 numbers per head','32 layers; 15 query heads per layer; 64 numbers per head; 5 shared key/value heads'],
 ['Possible next pieces','3 candidates in first exercise','2,048 text pieces','49,152 text pieces'],
 ['Reading window','3 input words','256 input pieces','App: 256 pieces; model native limit: 8,192'],
 ['Saved adjustable numbers','Exercise changes 3 output weights','1,088,256','361,821,120 base; 8,683,520 in uveitis adapter']],[104,109,136,W-72-349],10.3)
 s.para('A layer is a processing round. Heads mix different learned number patterns in parallel within that round; layers run in sequence. Heads do not have fixed jobs such as "grammar head".',11.2)
 s.table(['When?','Saved weights'],[['Training','Adjusted using known next-piece answers.'],['Validation','Used to choose a version/settings; no weight updates during the check.'],['Testing','Evaluated on separate examples; no weight updates.'],['Inference / generation','Read unchanged to continue the current input.']],[118,W-72-118],11)
 s.para('Current input and working numbers are separate from saved model weights and from app conversation records. All three may be on a server. Working state can be reused while generating; records may be stored and supplied again as input.',11.1)
 s.box('PAPER MODEL LIMIT','One positive summary multiplied by fixed output weights cannot change their ranking when the input changes. The paper teaches the calculation and update logic; the app\'s many-number patterns support richer input-dependent choices.','working',10.6)
 s.save()


def make_generation(path):
 s=Sheet(path);s.page('Repeatable does not mean verified.','A short guided experiment with next-piece selection.')
 s.box('KEEP SAVED WEIGHTS FIXED','Reset to the identical input before each comparison. Temperature and seed change selection, not the saved model weights.')
 s.table(['Try','What to do','What to notice'],[
 ['1. Highest score','Temperature 0. Generate, reset, generate again.','The highest-scoring piece is chosen. The seed does not control this choice.'],
 ['2. Repeat a draw','Temperature 0.8. Same input, same seed. Generate, reset, repeat.','The same seed can reproduce the same choice even though selection uses sampling.'],
 ['3. Change the draw','Keep temperature 0.8. Reset input; change the seed.','A different piece may be selected, but repetition is still possible.']],[100,204,W-72-304],11.2)
 s.heading('What these controls mean')
 s.para('Temperature changes how concentrated the next-piece chances are. Lower positive values favor the leading options more strongly; higher values spread chances more broadly.')
 s.para('A seed starts a repeatable stream of number draws. It does not calculate factual accuracy and does not supply new evidence.')
 s.box('ASK THE GROUP','If an incorrect answer appears five times, did we obtain five independent checks? No. Repeating a calculation or a draw is not independent scientific corroboration.','working')
 s.heading('Try the small calculator')
 s.para('Open tools/sampling-lab.html from the guide. It samples one piece from the paper example\'s scores; it is a one-step calculator, not a complete language model.',11.5)
 s.para('Full-app outputs may differ across hardware or software versions. A fixed seed helps reproduce sampling within a controlled setup; it is not a universal guarantee of identical text.',10.8)
 s.save()


def make_science(path):
 s=Sheet(path);s.page('Available text can lose a caveat.','Scientific check 1 / a deliberately constructed teaching illustration')
 s.box('FULL SOURCE - BOTH SENTENCES ARE VISIBLE',provenance['mouse_example']['source'])
 s.box('MISLEADING SUMMARY - CONSTRUCTED, NOT MODEL OUTPUT',provenance['mouse_example']['misleading_summary'],'working')
 s.heading('Discuss before revealing the explanation')
 s.para('Which qualification disappeared? What would you need to know before applying this statement to people?')
 s.heading('What the comparison shows')
 s.para('The source distinguishes an observation in mice from unknown human safety and effectiveness. The short summary drops those limits and makes a broader claim.')
 s.para('These two short source sentences fit comfortably within the tiny model\'s 256-piece reading window. Having all the source available does not guarantee a generated summary preserves every important qualification.')
 s.box('CHECK THE CLAIM, NOT JUST THE FLUENCY','Compare species, treatment, outcome, uncertainty and limitations with the original evidence. A plausible sentence is not a verification method.','working')
 s.heading('Instructor note')
 s.para('This illustration does not demonstrate why any particular model omitted a caveat. It does not establish that a generic completion "overrode" a qualification. If using a real output, preserve the complete input, model version and generation settings.',11.2)
 s.page('Specialist phrasing is not a source citation.','Scientific check 2 / a recorded adapted-model continuation')
 s.box('INPUT BEGINNING',record['prompt'])
 s.box('RECORDED UVEITIS-ADAPTED CONTINUATION',sentence[len(record['prompt']):].strip(),'working')
 s.heading('Search result')
 s.para('An exact-sentence search found no complete match in the extracted text of the 14 source publications. This illustrates specialist wording that is not an exact sentence quotation in that searched text.')
 s.box('WHAT THIS DOES NOT PROVE','It does not prove originality, rule out partial copying, or establish factual accuracy. Extraction may miss text. Fine-tuning can lead to copying as well as recombination.','working',11.5)
 s.heading('A practical scientific check')
 s.para('Define "immune privilege" and "homeostasis" in the study\'s setting, identify supporting sources and check whether they support the claim with its scope and qualifications. Specialist language alone is insufficient.')
 s.heading('About this example')
 s.para('A recorded continuation from the uveitis-adapted SmolLM2-360M model, generated at temperature 0. Use it to discuss specialist language and source checking.',11.2)
 s.save()


def make_takehome(path):
 s=Sheet(path);s.page('A model computes. You check.','Take-home guide / use the mechanism to make better decisions')
 for label,body in [
 ('1 / INPUT','The app turns text pieces into numbers. Its reading window limits how much input can contribute at once.'),
 ('2 / CALCULATION','Saved model weights produce fresh working numbers. Attention mixes visible values; it does not check whether claims are true.'),
 ('3 / GENERATION','Output scores become next-piece probabilities. Highest-score selection can repeat; sampling can vary. Neither proves accuracy.'),
 ('4 / TRAINING','Training adjusts saved weights. Fine-tuning continues adjustment on selected material; specialist phrasing can improve without guaranteeing correct claims.')]:
  s.box(label,body,'saved',11.6)
 s.heading('Match the check to the consequences')
 s.table(['If using AI for...','A useful check'],[['An email or a summary','Read for incorrect details, lost qualifications and sensitive information.'],['A code conversion','Run tests on known inputs; compare numbers, labels and missing-value behavior.'],['A scientific claim or citation','Open the original sources and verify their support, scope and limitations.']],[163,W-72-163],10.9)
 s.para('Supplying text changes the current input, not the saved model weights. An app may separately retain conversation records; check the service\'s handling of sensitive material.',11.2)
 s.save()

TERMS=[
 ('Token / text piece','One reusable piece of text, such as "upon" or part of a longer word. The tokenizer is the rule/tool that splits text into those pieces.'),
 ('Token ID','A number used as a name tag for a piece. ID 260 identifies a piece; it does not say what the piece means.'),
 ('Vocabulary / piece list','The complete list of pieces the model can read and produce. "unhappy" might be one entry, or two entries "un" and "happy".'),
 ('Saved weight / parameter','An adjustable number stored in the model, such as key multiplier wK = 0.5. Training can change it; ordinary generation does not.'),
 ('Embedding / number pattern','The saved list of numbers for a piece: our paper uses 1; the tiny model uses 128. More numbers allow richer combinations but require more storage and calculation.'),
 ('Query Q / saved query weight wQ','A calculated request used for matching. In paper, final token number 3 times saved wQ = 1 gives Q = 3.'),
 ('Key K / saved key weight wK','A calculated value to compare with Q. Paper "upon" has number 2: K = 2 x saved wK 0.5 = 1.'),
 ('Value V','The numerical information mixed using attention shares. In our simplified paper calculation, a token\'s supplied number is also its value.'),
 ('Attention / self-attention','A calculation of how strongly the input pieces contribute to a mixture; "self" means pieces within this same input. Matching scores become mixing shares.'),
 ('Head / layer','A head makes a learned attention mix. A layer is a round containing heads plus processing; heads work in parallel within a layer, while layers follow in sequence.'),
 ('Context / reading window','The input available for the current calculation, such as "Once upon a". The app reads at most its configured number of pieces at once.'),
 ('Logit / output score','A calculated score for a possible next piece, before turning all candidate scores into probabilities. It is not itself a probability.'),
 ('Softmax','A formula that exponentiates scores and divides by their total. It produces positive fractions totaling 1, or percentages totaling 100.'),
 ('Probability','The model\'s assigned chance for a next piece. A 61% next-piece probability is not a 61% chance that the resulting statement is scientifically true.'),
 ('Temperature / seed','Temperature adjusts the spread of sampling chances; 0 uses highest-score selection. A seed makes number draws repeatable within a controlled setup.'),
 ('Training / learning rate','Training compares predictions with known answers and adjusts saved weights. The learning rate controls the size of each adjustment.'),
 ('Pass / batch','A complete pass covers a defined training collection once. A batch is a group processed together. Randomly sampled stretches do not automatically cover every example.'),
 ('Validation / testing','Validation helps select a version or settings. Testing evaluates the chosen version on separate examples. These checking calculations do not update weights.'),
 ('Fine-tuning / adapter','Fine-tuning continues training on selected material. An adapter is an additional set of adjustable numbers; in our larger model, it alters calculations while base weights stay fixed.'),
 ('Working numbers / chat records','Working numbers are calculated for input and may be reused during generation. Chat records are separately stored application data that may later be supplied as input.')]

def make_glossary(path):
 s=Sheet(path)
 for part in range(2):
  s.page('Plain words for the moving parts',f'Quick reference / {"pieces and attention" if part==0 else "generation, training and checking"}')
  for term,definition in TERMS[part*10:(part+1)*10]:
   s.text(term,12.2,'GuideBold',TEAL,leading=16)
   s.text(definition,10.8,leading=14.0);s.y-=11
 s.save()

# The HTML counterparts give a brief explanation first and allow optional detail
# to be revealed, rather than placing long paragraphs in the primary route.
HTML_HEAD='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>
:root{{--ink:#15384b;--teal:#247a87;--orange:#c56a29;--line:#c7d6dc;--pale:#edf5f5;--cream:#fff3e7}}*{{box-sizing:border-box}}body{{font:19px/1.55 system-ui,sans-serif;margin:0;color:var(--ink);background:#f7fafb}}header{{background:var(--ink);color:white;padding:1.5rem max(1.2rem,calc((100vw - 1100px)/2))}}header a{{color:white}}main{{max-width:1100px;margin:auto;padding:1.4rem}}h1{{font-size:clamp(2rem,5vw,3rem);line-height:1.12;margin:.7rem 0}}h2{{font-size:1.5rem;margin:1.7rem 0 .7rem}}p{{margin:.65rem 0 1rem}}a{{color:var(--teal)}}.status{{font-size:.88rem}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:1rem}}.saved,.working,.panel{{padding:1.1rem 1.3rem;background:white;margin:1rem 0;border-radius:9px;border:2px solid var(--teal)}}.working{{border:2px dashed var(--orange);background:var(--cream)}}.saved{{background:var(--pale)}}.tag{{font-weight:750;font-size:.85rem;letter-spacing:.04em;text-transform:uppercase}}table{{border-collapse:collapse;width:100%;background:white;font-size:1rem}}td,th{{text-align:left;padding:.8rem;vertical-align:top;border:1px solid var(--line)}}th{{background:var(--ink);color:white}}.table-wrap{{overflow-x:auto}}details{{padding:1rem 1.2rem;border:1px solid var(--line);border-radius:8px;background:white;margin:1rem 0}}summary{{cursor:pointer;font-weight:700}}button{{font:inherit;cursor:pointer;padding:.65rem 1rem;border:1px solid var(--teal);border-radius:7px;background:white;color:var(--ink)}}button[aria-pressed=true]{{background:var(--pale)}}footer{{padding:2rem 0;font-size:.88rem}}code{{background:#e5eef1;padding:.1rem .3rem;border-radius:4px}}@media print{{body{{font-size:11pt;background:white}}header{{padding:0;color:var(--ink);background:white}}header a,.actions,button{{display:none}}main{{padding:0}}details{{break-inside:avoid}}details:not([open])>*:not(summary){{display:block}}}}</style><header><a href="../index.html">Instructor guide</a> / <a href="{slug}.pdf">Printable PDF</a><h1>{title}</h1></header><main><div class="actions"><button onclick="document.querySelectorAll('details').forEach(x=>x.open=true)">Open all explanations</button> <button onclick="window.print()">Print this page</button></div>'''
HTML_END='''<footer>Run Your Own Transformer-in-Paper Workshop / {version}</footer></main></html>'''

def box(label,body,working=False):return f'<section class="{"working" if working else "saved"}"><div class="tag">{label}</div><p>{body}</p></section>'
def details(title,body):return f'<details><summary>{title}</summary>{body}</details>'
def table(headers,rows):return '<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+x+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'

bridge_html=box('Saved model numbers - solid border','Training can adjust these. Ordinary generation reads them without changing them.')+box('Temporary working numbers - dashed border','Fresh input produces calculated keys, matching scores, mixing shares, summaries, output scores and probabilities.',True)
bridge_html+='<h2>Key weight is a saved multiplier. Key value is a calculated result.</h2>'+table(['Token','Token number','Saved wK','Calculated K'],[['Once','1','0.5','0.5'],['upon','2','0.5','1'],['a','3','0.5','1.5']])
bridge_html+=details('Why does the final word matter?', '<p>The final token\'s calculated query Q is compared with each contributing token\'s calculated key K. Those comparisons produce matching scores and mixing shares. In the paper exercise, a repeated token can have the same K across stretches; the matching score also depends on the final query.</p>')
bridge_html+='<p><a href="../references/interactive-bridge.html">Open the visual interactive bridge</a> for the transition from paper calculations to stored app model patterns.</p>'
bridge_html+='<h2>The same features across three scales</h2>'+table(['Feature','Paper','Tiny story model','SmolLM2-360M'],[['Pattern per piece','1 number','128 numbers','960 numbers'],['Layers and heads','1 simplified mix','4 layers; 4 heads per layer; 32 numbers/head','32 layers; 15 query heads/layer; 64 numbers/head; 5 shared key/value heads'],['Candidates','3 in first exercise','2,048','49,152'],['Reading window','3 words','256 pieces','App 256; native 8,192'],['Saved adjustable numbers','3 output weights updated','1,088,256','361,821,120 base + 8,683,520 adapter']])
bridge_html+=details('What are layers and heads?', '<p>A layer is a processing round. Its heads work in parallel to mix different learned numerical patterns. Layers follow in sequence. A head does not have a guaranteed fixed job such as grammar.</p>')
bridge_html+='<h2>When do saved weights change?</h2>'+table(['Stage','Saved weights'],[['Training','Adjusted using known next-piece answers.'],['Validation','Check to help choose version/settings; no weight updates.'],['Testing','Evaluate chosen model on separate examples; no weight updates.'],['Inference','Read unchanged to generate a continuation.']])
bridge_html+=box('Three kinds of information','<strong>Saved model weights</strong>, <strong>current input / working numbers</strong>, and <strong>application chat records</strong> are separate. All can reside on a server. Working state may be reused during generation; records may be stored and supplied again as input.',True)
bridge_html+=details('An important limit of our paper model','<p>Its positive one-number summary multiplied by fixed output weights cannot change candidate ranking across inputs. It demonstrates calculations and updates; the app\'s many-number patterns support richer choices. The paper summary 2.74 uses prepared rounded mixing shares 4%, 18%, 78%; it is neither a probability nor a saved weight.</p>')

generation_html=box('Fixed model, different selection','Reset to the identical prompt before each comparison. The saved weights stay fixed.')+table(['Try','Action','Observe'],[['Highest score','Temperature 0. Generate, reset, repeat.','Highest score chosen; seed does not control the choice.'],['Repeat a draw','Temperature 0.8; same input and seed.','Sampling can reproduce identical output.'],['Change the draw','Temperature 0.8; reset input, change seed.','Output may vary; repeated choices remain possible.']])
generation_html+='<h2>Try the one-step calculator</h2><p><a href="../tools/sampling-lab.html">Open the sampling lab</a>. It selects one piece using the paper example\'s scores; it is not a complete language model.</p>'
generation_html+=details('What is temperature?', '<p>It changes the concentration of sampling chances. Lower positive values favor leaders more strongly; higher values spread chances. Temperature 0 uses highest-score selection.</p>')+details('What does a seed do?', '<p>It starts a repeatable number-draw stream. It does not supply new evidence or calculate scientific accuracy. Hardware/software differences can affect reproducibility in full models.</p>')
generation_html+=box('Discuss','An incorrect answer appears five times. Did we obtain five independent scientific checks?',True)+details('Instructor explanation','<p>No. Repeated calculation or sampling does not independently corroborate the claim.</p>')

science_html='<h2>1 / Can a complete source lose a qualification?</h2>'+box('Full source - constructed teaching example',html.escape(provenance['mouse_example']['source']))+box('Misleading summary - constructed, not model output',html.escape(provenance['mouse_example']['misleading_summary']),True)
science_html+=details('Discuss, then reveal','<p>The source distinguishes a mouse observation from unknown human safety and effectiveness. The summary omits that qualification. Both source sentences fit comfortably within a 256-piece reading window. This illustrates why availability does not guarantee faithful use; it does not demonstrate a specific failure mechanism in a measured model run.</p>')
science_html+='<h2>2 / Is specialist phrasing a quotation?</h2>'+box('Recorded input beginning',html.escape(record['prompt']))+box('Recorded adapted continuation',html.escape(sentence[len(record['prompt']):].strip()),True)
science_html+='<p><strong>No complete sentence match</strong> was found in the extracted text of the 14 source publications.</p>'
science_html+=details('What does this search establish?', '<p>Only that the complete sentence was absent from the searched extracted text. It does not prove originality, exclude partial copying, or verify the claim. Fine-tuning can produce copying as well as recombination. PDF extraction can omit content.</p>')
science_html+=details('About this example','<p>A recorded continuation from the uveitis-adapted SmolLM2-360M model at temperature 0. Use it to discuss specialist language and source checking.</p>')
science_html+='<h2>3 / Match verification to consequences</h2>'+table(['Task','A useful check'],[['Email','Confirm names, dates, intent and sensitive information.'],['Summary','Compare key claims, uncertainties, species and limitations with source.'],['Python-to-R conversion','Test known inputs; compare numerical results, missing values and grouping.'],['Claim or citation','Open original sources; check that evidence supports the actual claim.']])+box('Transformation can still be consequential','Supplied facts or code do not remove the need to check the output. What could fail, can you detect it, and what happens if you miss it?',True)

takehome_html=''.join(box(label,body) for label,body in [('Input','Text pieces become numbers within a limited reading window.'),('Calculation','Saved weights produce fresh working numbers. Attention mixes values; it does not verify claims.'),('Generation','Next-piece probabilities support highest-score choice or sampling. Repeatability does not verify truth.'),('Training','Saved weights change. Fine-tuning can improve specialist phrasing without guaranteeing accuracy.')])
takehome_html+='<h2>Before you rely on an output</h2>'+table(['Ask','Example'],[['What could be wrong?','A caveat, citation, unit or code behavior.'],['How can I check?','Original sources, known data, tests, direct inspection.'],['What are the consequences?','Match checking effort to potential harm or wasted effort.']])+details('What about pasted text and privacy?', '<p>Pasted text changes the current input, not saved model weights during ordinary inference. The application may separately retain conversation records. Check the actual service before supplying sensitive material.</p>')
glossary_html='<p>Open only the terms you need. Each explanation includes a concrete teaching connection.</p>'+''.join(details(html.escape(t),'<p>'+html.escape(d)+'</p>') for t,d in TERMS)

specs=[
 ('numbers-and-bridge','Saved numbers and the bridge to real models',make_bridge,bridge_html,'Participants and instructors','Distinguish saved weights from temporary calculations and compare the paper, tiny and larger models.'),
 ('generation-and-seeds','Repeatability, temperature and seeds',make_generation,generation_html,'Participants with instructor facilitation','Run a short controlled selection demonstration; separate repetition from scientific corroboration.'),
 ('scientific-checks','Scientific checks: qualifications, adaptation and evidence',make_science,science_html,'Participants with instructor facilitation','Discuss a constructed caveat example and a recorded adapted continuation with a source check.'),
 ('take-home','A model computes. You check.',make_takehome,takehome_html,'Participants','Take away a one-page mechanism recap and practical verification prompts.'),
 ('glossary','Plain words for the moving parts',make_glossary,glossary_html,'Participants and instructors','Look up brief definitions and examples without interrupting the main workshop.')]
entries=[]
for slug,title,builder,body,audience,purpose in specs:
 pdf=OUT/(slug+'.pdf');builder(pdf)
 page_count=len(PdfReader(pdf).pages)
 hp=OUT/(slug+'.html');hp.write_text(HTML_HEAD.format(title=html.escape(title),slug=slug)+body+HTML_END.format(version=VERSION))
 for ext in ('pdf','html'):
  entries.append({'path':f'handouts/{slug}.{ext}','title':title,'audience':audience,'description':purpose,'pages':page_count if ext=='pdf' else None,'generated_by':'scripts/03_build_handouts.py','how_used':'Print the PDF or open the matching HTML; optional details expand on screen.', 'release':'2.0.0'})
(CONTENT/'handout-file-descriptions.json').write_text(json.dumps(entries,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'outputs':len(entries),'pdf_pages':{s[0]:len(PdfReader(OUT/(s[0]+'.pdf')).pages) for s in specs},'uveitis_normalized_exact_match':found},indent=2))
