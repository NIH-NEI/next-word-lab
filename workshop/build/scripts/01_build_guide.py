#!/usr/bin/env python3
"""Build the instructor manual and four planning documents from one JSON source.

Run from any folder:
    python workshop/build/scripts/01_build_guide.py

Inputs: content/instructor-content.json (all prose, teaching prompts and tables).
Outputs: guide.html; instructor-guide.pdf; planning/{four names}.{html,pdf};
         manual-file-descriptions.json; qa/manual/build-validation.json.

Parameters: no command-line options. A4 paper, Arial 11.1 pt body and 15
manual pages are intentional layout settings; planning sheets have 1/2/1/2
pages. Tables use smaller 9.6 pt type to preserve readable column widths.
So what: editing the source content and rerunning this script keeps HTML and
PDF wording aligned. It does not modify the app, original pilot materials,
model files or manuscript. Re-run page rendering after any content change.
"""
from pathlib import Path
import html,json,math,re
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph,Table,TableStyle,Spacer,Flowable,KeepTogether,Frame
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader
from build_paths import SOURCE, OUTPUT as R
D=json.loads((SOURCE/'content/instructor-content.json').read_text())
BLUE=colors.HexColor('#153b52');TEAL=colors.HexColor('#176f76');LIGHT=colors.HexColor('#edf5f7');INK=colors.HexColor('#223c49');MUTED=colors.HexColor('#506773');LINE=colors.HexColor('#c6d7de');ORANGE=colors.HexColor('#9c4916')
# Cross-platform font choice. An explicit directory can be supplied by teachers.
import os
font_sets=[]
if os.environ.get('WORKSHOP_FONT_DIR'):
 font_sets.append((Path(os.environ['WORKSHOP_FONT_DIR']),['Arial.ttf','Arial Bold.ttf','Arial Italic.ttf']))
font_sets += [(Path('/System/Library/Fonts/Supplemental'),['Arial.ttf','Arial Bold.ttf','Arial Italic.ttf']), (Path('/usr/share/fonts/truetype/liberation2'),['LiberationSans-Regular.ttf','LiberationSans-Bold.ttf','LiberationSans-Italic.ttf']), (Path('/usr/share/fonts/truetype/dejavu'),['DejaVuSans.ttf','DejaVuSans-Bold.ttf','DejaVuSans-Oblique.ttf'])]
for directory,names in font_sets:
 if all((directory/n).is_file() for n in names):
  for name,file in zip(['Guide','GuideBold','GuideItalic'],names):pdfmetrics.registerFont(TTFont(name,str(directory/file)))
  break
else:
 from reportlab.pdfbase.pdfmetrics import Font
 for name,builtin in [('Guide','Helvetica'),('GuideBold','Helvetica-Bold'),('GuideItalic','Helvetica-Oblique')]:pdfmetrics.registerFont(Font(name,builtin,'WinAnsiEncoding'))
pdfmetrics.registerFontFamily('Guide',normal='Guide',bold='GuideBold',italic='GuideItalic',boldItalic='GuideBold')
S={
 'body':ParagraphStyle('body',fontName='Guide',fontSize=11.1,leading=14.6,textColor=INK,spaceAfter=8),
 'summary':ParagraphStyle('summary',fontName='Guide',fontSize=12,leading=16,textColor=TEAL,spaceAfter=13),
 'h':ParagraphStyle('heading',fontName='GuideBold',fontSize=12.2,leading=15.2,textColor=BLUE,spaceBefore=8,spaceAfter=6),
 'title':ParagraphStyle('title',fontName='GuideBold',fontSize=24,leading=27.5,textColor=BLUE,spaceAfter=11),
 'kicker':ParagraphStyle('kicker',fontName='GuideBold',fontSize=8.8,leading=11,textColor=TEAL,spaceAfter=8),
 'table':ParagraphStyle('table',fontName='Guide',fontSize=9.6,leading=12.3,textColor=INK),
 'th':ParagraphStyle('th',fontName='GuideBold',fontSize=9.6,leading=12.3,textColor=colors.white),
 'box':ParagraphStyle('box',fontName='Guide',fontSize=10.5,leading=13.7,textColor=INK),
 'boxtitle':ParagraphStyle('boxtitle',fontName='GuideBold',fontSize=10.2,leading=13,textColor=BLUE,spaceAfter=5),
 'list':ParagraphStyle('list',fontName='Guide',fontSize=11.0,leading=14.4,textColor=INK,leftIndent=12,firstLineIndent=-10,spaceAfter=6),
}
def clean(s):
    return str(s).replace('\u2011','-').replace('\u2013','-').replace('\u2014','; ').replace('\u2019',"'").replace('\u2018',"'").replace('\u201c','"').replace('\u201d','"').replace('\u2026','...')
def P(t,k='body'):
    return Paragraph(html.escape(clean(t)).replace('\n','<br/>'),S[k])
class FlowMap(Flowable):
    def __init__(self,steps):super().__init__();self.steps=steps;self.height=62
    def wrap(self,w,h):self.width=w;return w,self.height
    def draw(self):
        c=self.canv;n=len(self.steps);gap=12;bw=(self.width-gap*(n-1))/n
        for i,t in enumerate(self.steps):
            x=i*(bw+gap);c.setFillColor(LIGHT);c.setStrokeColor(LINE);c.roundRect(x,12,bw,43,6,fill=1,stroke=1)
            c.setFillColor(TEAL);c.setFont('GuideBold',10);c.drawCentredString(x+bw/2,39,str(i+1))
            c.setFont('Guide',8.5);c.setFillColor(INK);c.drawCentredString(x+bw/2,23,t)
            if i<n-1:
                c.setStrokeColor(TEAL);c.line(x+bw+2,32,x+bw+gap-2,32);c.line(x+bw+gap-5,35,x+bw+gap-2,32);c.line(x+bw+gap-5,29,x+bw+gap-2,32)
def flowables(page,width):
    f=[P(page['kicker'],'kicker'),P(page['title'],'title'),P(page['summary'],'summary')]
    for b in page['blocks']:
        t=b['type']
        if t=='p':f.append(P(b['text']))
        elif t=='h':f.append(P(b['text'],'h'))
        elif t=='list':
            for item in b['items']:
                f.append(P(item if item.startswith('[ ]') else '- '+item,'list'))
        elif t=='flow':f.extend([FlowMap(b['steps']),Spacer(1,6)])
        elif t=='table':
            widths=[width*x for x in (b.get('widths') or [1/len(b['head'])]*len(b['head']))]
            data=[[P(x,'th') for x in b['head']]]+[[P(x,'table') for x in row]for row in b['rows']]
            tb=Table(data,colWidths=widths,hAlign='LEFT',repeatRows=1)
            tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),BLUE),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f4f7f8')]),('LINEBELOW',(0,0),(-1,0),.7,BLUE),('LINEBELOW',(0,1),(-1,-1),.4,LINE)]))
            f.extend([tb,Spacer(1,9)])
        elif t in ('box','qa'):
            training=b.get('kind')=='training'
            title=b.get('title') if t=='box' else 'Check understanding: '+b['question']
            text=b.get('text') if t=='box' else b['answer']
            contents=[P(title,'boxtitle'),P(text,'box')]
            tb=Table([[contents]],colWidths=[width],hAlign='LEFT')
            tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#fff2e5') if training else LIGHT),('BOX',(0,0),(-1,-1),1.2,ORANGE if training else LINE),('LINEBEFORE',(0,0),(0,-1),4,ORANGE if training else TEAL),('LEFTPADDING',(0,0),(-1,-1),11),('RIGHTPADDING',(0,0),(-1,-1),10),('TOPPADDING',(0,0),(-1,-1),10),('BOTTOMPADDING',(0,0),(-1,-1),10)]))
            f.extend([tb,Spacer(1,9)])
    return f
PDF_CHECK=[]
def build_pdf(path,pages):
    path.parent.mkdir(parents=True,exist_ok=True)
    c=Canvas(str(path),pagesize=A4,pageCompression=1)
    c.setTitle(D['title'] if path.name=='instructor-guide.pdf' else pages[0]['title'])
    c.setAuthor('The Next Word Lab workshop teaching package')
    c.setSubject('Instructor preparation, logistics and step-by-step workshop delivery')
    W,H=A4;margin=43;width=W-2*margin;bottom=47;top=H-43
    for n,page in enumerate(pages,1):
        c.setStrokeColor(TEAL);c.setLineWidth(3);c.line(margin,H-25,W-margin,H-25)
        c.bookmarkPage(page['id']);c.addOutlineEntry(page['title'],page['id'],0,False)
        story=flowables(page,width)
        frame=Frame(margin,bottom,width,top-bottom,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0,showBoundary=0)
        frame.addFromList(story,c)
        if story:
            remaining=[type(x).__name__ for x in story]
            raise RuntimeError(f'Layout overflow: {path.name} page {n} {page["title"]}: {remaining}')
        c.setFont('Guide',8);c.setFillColor(MUTED);c.drawString(margin,26,'v2.0.0 | 19 November 2026');c.drawRightString(W-margin,26,f'{n} / {len(pages)}')
        c.showPage()
    c.save()
    reader=PdfReader(str(path));assert len(reader.pages)==len(pages)
    text='\n'.join(p.extract_text() or '' for p in reader.pages)
    assert all(p['title'][:25].lower() in text.lower() for p in pages)
    PDF_CHECK.append({'path':str(path.relative_to(R)),'pages':len(reader.pages),'bytes':path.stat().st_size,'layout_overflow':False,'text_characters':len(text)})
CSS='''
:root{--ink:#183b4d;--muted:#526b78;--teal:#176f76;--pale:#eef5f7;--line:#c8d9e0;--orange:#a34a14;--paper:#fff;--bg:#f3f6f8}*{box-sizing:border-box}html{scroll-behavior:smooth}body{font:18px/1.62 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;margin:0;color:var(--ink);background:var(--bg)}a{color:#12606e;text-underline-offset:3px}button,input,select{font:inherit}button,.button{cursor:pointer;border:1px solid var(--line);background:white;color:var(--ink);border-radius:8px;padding:9px 14px;display:inline-block;text-decoration:none}button:hover,.button:hover{background:var(--pale)}button.primary{background:var(--teal);color:white;border-color:var(--teal)}button:disabled{opacity:.45;cursor:default}a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid #d97b25;outline-offset:4px}.topbar{position:sticky;top:0;z-index:20;background:#ffffffef;border-bottom:1px solid var(--line);padding:12px 25px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;backdrop-filter:blur(8px)}.brand{font-weight:800;margin-right:auto}.badge{font-size:13px;padding:4px 9px;border-radius:20px;background:var(--pale);border:1px solid var(--line)}.layout{display:grid;grid-template-columns:255px minmax(0,1fr);max-width:1480px;margin:auto}.side{padding:25px 17px;align-self:start;position:sticky;top:88px;max-height:calc(100vh - 105px);overflow:auto}.side h2{font-size:15px;color:var(--muted);text-transform:uppercase;letter-spacing:.09em}.side button{display:block;width:100%;text-align:left;font-size:15px;line-height:1.4;margin:5px 0;border:0;background:transparent}.side button.active{background:#dcecf0;border-left:4px solid var(--teal);font-weight:700}.content{min-width:0;padding:30px 35px 80px}.page{background:var(--paper);padding:32px 40px;border:1px solid var(--line);border-radius:14px;box-shadow:0 6px 20px #183b4d05;margin-bottom:26px}.page[hidden]{display:none}.kicker{font-size:13px;letter-spacing:.11em;text-transform:uppercase;font-weight:750;color:var(--teal)}h1,h2,h3{line-height:1.2}h1{font-size:clamp(30px,3.3vw,46px);margin:9px 0 18px}h2{font-size:25px;margin:28px 0 12px}h3{font-size:20px}.summary{font-size:21px;color:var(--teal);line-height:1.5}.box{padding:18px 20px;background:var(--pale);border:1px solid var(--line);border-left:5px solid var(--teal);border-radius:8px;margin:20px 0}.box strong{display:block;margin-bottom:7px}.training{background:#fff2e5;border-color:#e1b895;border-left-color:var(--orange)}.box p{margin:0}.flow{display:flex;gap:10px;align-items:stretch;margin:25px 0}.flow div{position:relative;flex:1;text-align:center;padding:15px 6px;background:var(--pale);border:1px solid var(--line);border-radius:8px;font-size:14px}.flow span{display:block;font-weight:800;font-size:23px;color:var(--teal)}ul{padding-left:23px}li{margin:9px 0}table{border-collapse:collapse;width:100%;font-size:16px;margin:20px 0}th{text-align:left;background:var(--ink);color:white}td,th{padding:12px 11px;vertical-align:top;border-bottom:1px solid var(--line)}tr:nth-child(even)td{background:#f4f7f8}.tablewrap{overflow-x:auto}details{background:#f4f8f9;border:1px solid var(--line);border-radius:8px;margin:20px 0;padding:15px 18px}summary{font-weight:700;cursor:pointer}details p{padding-top:8px}.controls{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:20px}.controls label{font-size:15px}.progress{flex:1;min-width:90px;background:#dae6ea;height:7px;border-radius:9px}.progress div{height:7px;background:var(--teal);border-radius:9px;transition:width .2s}.stepcount{font-size:14px;color:var(--muted)}.check{display:flex;gap:12px;align-items:flex-start;cursor:pointer}.check input{width:20px;height:20px;margin-top:6px;flex:0 0 auto}.check input:checked+span{text-decoration:line-through;color:var(--muted)}.checkline{list-style:none;margin-left:-23px}.inline-note{font-size:15px;color:var(--muted)}.bottomcontrols{display:flex;gap:12px;justify-content:space-between;margin-top:22px}.printest{margin:24px 0;padding:20px;border:1px dashed var(--teal);border-radius:9px;background:#f7fbfb}.printest input[type=number]{width:75px;padding:6px}.status{font-size:15px;color:var(--muted)}.timer{font-variant-numeric:tabular-nums;font-size:18px;font-weight:750}.notice{font-size:15px;margin:0 0 20px;color:var(--muted)}.planningbody{max-width:1150px;margin:auto;padding:25px}.planningbody .page{margin:25px 0}.sr{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0)}@media(max-width:900px){.layout{display:block}.side{position:static;max-height:none;padding:10px 20px}.side nav{display:flex;overflow:auto}.side button{min-width:180px;width:auto}.side h2{margin:8px 0}.content{padding:15px}.page{padding:24px}.flow{flex-wrap:wrap}.flow div{min-width:95px}.topbar{position:static}}@media print{body{font:11pt/1.45 Arial,sans-serif;background:white}.topbar,.side,.controls,.bottomcontrols,.printest,.notice,.noprint{display:none!important}.layout{display:block}.content,.planningbody{padding:0;max-width:none}.page{display:block!important;border:0;box-shadow:none;padding:0;break-after:page}.page:last-child{break-after:auto}.page[hidden]{display:block!important}h1{font-size:24pt}h2{font-size:14pt}table{font-size:9pt}.box,details{break-inside:avoid}details p{display:block}td,th{padding:7px}a{color:inherit;text-decoration:none}}
'''
def esc(s):return html.escape(str(s),quote=True)
def html_block(b,idx,base=''):
    t=b['type']
    if t=='p':return '<p>'+esc(b['text'])+'</p>'
    if t=='h':return '<h2>'+esc(b['text'])+'</h2>'
    if t=='box':return f'<aside class="box {esc(b.get("kind",""))}"><strong>{esc(b["title"])}</strong><p>{esc(b["text"])}</p></aside>'
    if t=='qa':return f'<details><summary>{esc(b["question"])}</summary><p>{esc(b["answer"])}</p></details>'
    if t=='flow':return '<div class="flow" aria-label="Workshop learning route">'+''.join(f'<div><span>{n}</span>{esc(t)}</div>'for n,t in enumerate(b['steps'],1))+'</div>'
    if t=='list':
        out=[]
        for n,s in enumerate(b['items']):
            if s.startswith('[ ]'):
                out.append(f'<li class="checkline"><label class="check"><input type="checkbox" data-check="{idx}-{n}"><span>{esc(s[3:].strip())}</span></label></li>')
            else:out.append('<li>'+esc(s)+'</li>')
        return '<ul>'+''.join(out)+'</ul>'
    if t=='table':return '<div class="tablewrap"><table><thead><tr>'+''.join('<th scope="col">'+esc(s)+'</th>'for s in b['head'])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(s)+'</td>'for s in row)+'</tr>'for row in b['rows'])+'</tbody></table></div>'
    return ''
def section_html(p,i):
    return f'<section class="page" id="{p["id"]}" data-index="{i}" tabindex="-1"><div class="kicker">{esc(p["kicker"])}</div><h1>{esc(p["title"])}</h1><p class="summary">{esc(p["summary"])}</p>'+''.join(html_block(b,f'{p["id"]}-{n}')for n,b in enumerate(p['blocks']))+'</section>'
CHECKJS='''document.querySelectorAll('[data-check]').forEach(el=>{const k='tip-v2-check-'+el.dataset.check;try{el.checked=localStorage.getItem(k)==='1'}catch{}el.addEventListener('change',()=>{try{localStorage.setItem(k,el.checked?'1':'0')}catch{}})});'''
JS='''
const pages=[...document.querySelectorAll('.page')],nav=[...document.querySelectorAll('[data-go]')];let cur=0,all=false,seconds=600,ticking=null;const $=id=>document.getElementById(id);function go(n,focus=false){cur=Math.max(0,Math.min(pages.length-1,n));pages.forEach((p,i)=>p.hidden=!all&&i!==cur);nav.forEach(b=>{let on=+b.dataset.go===cur;b.classList.toggle('active',on);b.setAttribute('aria-current',on?'step':'false')});$('position').textContent=`${cur+1} / ${pages.length}`;$('progressbar').style.width=((cur+1)/pages.length*100)+'%';$('prev').disabled=cur===0;$('next').disabled=cur===pages.length-1;$('bottomprev').disabled=cur===0;$('bottomnext').disabled=cur===pages.length-1;history.replaceState(null,'','#'+pages[cur].id);if(focus){pages[cur].focus({preventScroll:true});window.scrollTo({top:0,behavior:'smooth'})}}
nav.forEach(b=>b.addEventListener('click',()=>go(+b.dataset.go,true)));$('prev').onclick=$('bottomprev').onclick=()=>go(cur-1,true);$('next').onclick=$('bottomnext').onclick=()=>go(cur+1,true);$('showall').addEventListener('change',e=>{all=e.target.checked;go(cur)});document.addEventListener('keydown',e=>{if(/INPUT|TEXTAREA|SELECT|BUTTON|SUMMARY/.test(e.target.tagName))return;if(e.key==='ArrowRight'){go(cur+1,true);e.preventDefault()}if(e.key==='ArrowLeft'){go(cur-1,true);e.preventDefault()}});$('expand').onclick=()=>{const visible=pages.filter(p=>!p.hidden);let open=visible.some(p=>[...p.querySelectorAll('details')].some(d=>!d.open));visible.forEach(p=>p.querySelectorAll('details').forEach(d=>d.open=open));$('expand').textContent=open?'Hide instructor answers':'Reveal instructor answers'};function clock(){$('clock').textContent=String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0')}$('starttimer').onclick=()=>{if(ticking){clearInterval(ticking);ticking=null;$('starttimer').textContent='Start timer'}else{ticking=setInterval(()=>{seconds=Math.max(0,seconds-1);clock();if(!seconds){clearInterval(ticking);ticking=null;$('starttimer').textContent='Start timer'}},1000);$('starttimer').textContent='Pause timer'}};$('resettimer').onclick=()=>{if(ticking){clearInterval(ticking);ticking=null}$('starttimer').textContent='Start timer';seconds=+$('minutes').value*60;clock()};$('minutes').onchange=()=>{$('resettimer').click()};let ix=pages.findIndex(p=>'#'+p.id===location.hash);go(ix<0?0:ix);clock();
let catalogue={files:[{path:'participant/participant-pack.pdf',pages:13}]};async function estimate(){const n=Math.max(1,Math.min(100,+$('learners').value||1)),paired=$('pairs').checked,copies=(paired?Math.ceil(n/2):n)+2;const pack=catalogue?.files?.find(f=>f.path==='participant/participant-pack.pdf');$('printresult').textContent=pack?.pages?`${copies} participant packs (${paired?'one per pair':'one per person'} + 2 spares) x ${pack.pages} pages = ${copies*pack.pages} single-sided sheets, plus separate instructor and second-example copies.`:`Prepare ${copies} participant packs (${paired?'one per pair':'one per person'} + 2 spares). See the portal catalogue for each PDF's exact page count.`}$('learners').oninput=estimate;$('pairs').onchange=estimate;if(location.protocol!=='file:')fetch('assets/file-catalogue.json').then(r=>{if(!r.ok)throw Error('catalogue');return r.json()}).then(d=>{catalogue=d;estimate()}).catch(()=>estimate());estimate();
'''
def build_html():
    pages=D['manual'];nav=''.join(f'<button type="button" data-go="{i}">{i+1:02d} · {esc(p["title"])}</button>'for i,p in enumerate(pages))
    opts=''.join(f'<option value="{n}" {"selected" if n==10 else ""}>{n} min</option>'for n in (1,3,5,10,15,20,25))
    doc='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(D['title'])+'</title><style>'+CSS+'</style></head><body>'
    doc+='''<header class="topbar"><a class="brand" href="index.html">Transformer-in-Paper · Instructor kit</a><span class="badge">v2.0.0</span><a class="button" href="instructor-guide.pdf">Manual PDF</a><button onclick="window.print()">Print</button></header><div class="layout"><aside class="side"><h2>Teach step by step</h2><nav aria-label="Guide sections">'''+nav+'''</nav></aside><main class="content"><p class="notice">Instructor teaching view. Worked answers are hidden until opened.</p><div class="controls"><button id="prev" aria-label="Previous section">← Previous</button><span id="position" class="stepcount"></span><div class="progress" aria-hidden="true"><div id="progressbar"></div></div><button class="primary" id="next">Next →</button><label><input id="showall" type="checkbox"> Show all sections</label><button id="expand">Reveal instructor answers</button></div><div class="controls"><label for="minutes">Section timer</label><select id="minutes">'''+opts+'''</select><span class="timer" id="clock" role="timer" aria-label="Section time remaining">10:00</span><button id="starttimer">Start timer</button><button id="resettimer">Reset</button></div>'''
    doc+=''.join(section_html(p,i)for i,p in enumerate(pages))
    doc+='''<div class="bottomcontrols"><button id="bottomprev">← Previous section</button><button id="bottomnext">Next section →</button></div><aside class="printest"><h2>Quick print estimate</h2><label>Participants <input id="learners" type="number" min="1" max="100" value="12"></label> <label><input id="pairs" type="checkbox"> Share one pack per pair</label><p id="printresult" aria-live="polite"></p><p class="status">The core participant pack has 13 pages. When served over HTTP, the file catalogue refreshes the count. No participant information is sent anywhere; checkboxes save only on this browser.</p><p><a href="planning/printing-and-packing.html">Printing sheet</a> · <a href="index.html#catalogue">All files and folders</a> · <a href="tools/calculators.html">Calculators</a> · <a href="tools/sampling-lab.html">Sampling companion</a></p></aside></main></div><script>'''+JS+CHECKJS+'</script></body></html>'
    (R/'guide.html').write_text(doc)
    for name,pages in D['planning'].items():
        body=''.join(section_html(p,i)for i,p in enumerate(pages))
        s='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(pages[0]['title'])+'</title><style>'+CSS+'</style></head><body><header class="topbar"><a class="brand" href="../index.html">Instructor kit</a><a class="button" href="../guide.html">Guided manual</a><a class="button" href="'+name+'.pdf">PDF</a><button onclick="print()">Print</button></header><main class="planningbody">'+body+'</main><script>'+CHECKJS+'</script></body></html>'
        (R/'planning'/f'{name}.html').write_text(s)
build_pdf(R/'instructor-guide.pdf',D['manual'])
for name,pages in D['planning'].items():build_pdf(R/'planning'/f'{name}.pdf',pages)
build_html()
descriptions={
 'guide.html':{'title':D['title'],'description':'Interactive instructor walkthrough with fifteen teaching sections, collapsible worked answers, section timer, print estimator and practical facilitation prompts.','audience':'Instructor','used_for':'Read before teaching, then follow the guided delivery route.','generated_by':'scripts/01_build_guide.py'},
 'instructor-guide.pdf':{'title':'Complete instructor manual','description':'Fifteen-page printable guide covering setup, logistics, every activity, worked explanations, fallbacks and 60/90/120-minute routes.','audience':'Instructor','used_for':'Preparation and facilitator reference.','generated_by':'scripts/01_build_guide.py','pages':15},
 'content/instructor-content.json':{'title':'Instructor guide source content','description':'Single source of truth for manual and planning-sheet prose, tables, prompts and answers.','audience':'Maintainer','used_for':'Edit this source and rebuild the matching HTML/PDF documents.','generated_by':'Editorial source'},
 'scripts/01_build_guide.py':{'title':'Build instructor manual and planning documents','description':'Documented Python generator using ReportLab for printable PDFs and standalone HTML for interactive teaching resources.','audience':'Maintainer','used_for':'Rebuild five PDFs and five HTML files consistently.','generated_by':'Source script'},
}
for name,pages in D['planning'].items():
    for ext in ('html','pdf'):
        descriptions[f'planning/{name}.{ext}']={'title':pages[0]['title'],'description':{'90-minute-agenda':'One-page 90-minute workshop agenda, with 60/120-minute alternatives and time-saving priorities.','preparation-checklist':'Two-page staged preparation and on-the-day checklist; HTML checkboxes are saved in this browser.','printing-and-packing':'One-page printing quantities, pack order, access resources and supplies checklist.','troubleshooting':'Two-page practical response guide for numerical confusion, app access, slow generation, accessibility and limited time.'}[name],'audience':'Instructor','used_for':{'90-minute-agenda':'Keep beside the teaching computer.','preparation-checklist':'Use before and on the day.','printing-and-packing':'Print and assemble materials.','troubleshooting':'Resolve confusion or switch to the offline route.'}[name],'generated_by':'scripts/01_build_guide.py','pages':len(pages) if ext=='pdf' else None}
(SOURCE/'manual-file-descriptions.json').write_text(json.dumps(descriptions,indent=2)+'\n')
(SOURCE/'qa/manual').mkdir(parents=True,exist_ok=True)
(SOURCE/'qa/manual/build-validation.json').write_text(json.dumps({'status':'PASS','pdfs':PDF_CHECK,'html_files':5,'all_page_layouts_fit':True,'source':'content/instructor-content.json'},indent=2)+'\n')
print(json.dumps({'pdfs':PDF_CHECK,'html_files':5,'source_pages':len(D['manual'])},indent=2))
