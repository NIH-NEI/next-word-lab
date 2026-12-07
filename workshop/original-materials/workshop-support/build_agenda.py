"""Generate a one-page instructor agenda, matching HTML and invitation draft.
Run with Python containing reportlab and pypdf. Timing is a pilot recommendation.
"""
from pathlib import Path
from html import escape as e
import json
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from pypdf import PdfReader
R=Path(__file__).resolve().parent
rows=[
('00-03','3 min','Welcome and access','Explain the practical focus; distribute questionnaire and anonymous-number slips.'),
('03-13','10 min','Opening questionnaire','Allow quiet individual work; collect both pages. No answer feedback.'),
('13-18','5 min','Story and the big picture','Introduce the Ben story, text pieces and the five-card activity.'),
('18-43','25 min','Hands-on paper model','Starting numbers → attention mix → scores → probabilities → weight update. Use the calculator; protect the final save step.'),
('43-50','7 min','Second example and bridge','Show how another stretch adjusts the same weights; map the paper exercise to the real model.'),
('50-68','18 min','Learning Lab walkthrough','Follow the app stages; distinguish training from inference and saved weights from temporary calculations.'),
('68-80','12 min','Fine-tuning Lab','Compare original and adapted tiny-model outputs using the same input and settings. Prefer a prepared checkpoint.'),
('80-90','10 min','Larger-model comparison','Show SmolLM2-360M base versus uveitis-adapted output; discuss fluency, evidence and scientific checking.'),
('90-96','6 min','Use cases and questions','Invite one scientific and one everyday application; ask what participants would verify.'),
('96-106','10 min','Closing questionnaire','Same instructions, individual conditions and time allowance. Request the same anonymous number; collect before answer discussion.'),
('106-110','4 min','Take-home and close','Share resources and one practical checking habit; finish 10 minutes before the slot ends.'),
]
intro='Two-hour booking; planned finish at 110 minutes. Keep the final 10 minutes as an overrun buffer rather than a required activity.'
notes=[
'Questionnaire timing: allow 10 minutes each, including the two written responses. This is a starting recommendation, not a validated completion time; pilot with representative participants.',
'Use the same time limit and instructions at both administrations. If the pilot shows that 10 minutes is insufficient, use 12 minutes each and shorten demonstrations by four minutes.',
'Keep questionnaire headings neutral, as currently designed. Explain voluntary participation using the approved participant information; do not misrepresent research use.',
'Before arrival: test the app, projection and calculators; preload models; prepare printed cards, questionnaires, answer keys and saved outputs. Tell participants how to retain their random number.',
'If running late: shorten live generation, skip a live fine-tuning run and use the saved adapted model. Preserve the paper weight update, bridge and closing questionnaire.',
'This 110-minute agenda supersedes the earlier suggested 100-minute run sheet for this session. Use that run sheet for detailed facilitation prompts.',
]
styles=getSampleStyleSheet()
styles['Title'].fontSize=22;styles['Title'].leading=26
styles['BodyText'].fontSize=9;styles['BodyText'].leading=12
flow=[Paragraph('Instructor agenda | From paper to practical LLM use',styles['Title']),Paragraph(e(intro),styles['BodyText']),Spacer(1,12)]
tab=[[Paragraph('<b>'+x+'</b>',styles['BodyText']) for x in ['Elapsed','Time','Activity','Instructor focus']]]
for r in rows:tab.append([Paragraph(e(x),styles['BodyText']) for x in r])
t=Table(tab,colWidths=[49,40,131,299],repeatRows=1,hAlign='LEFT')
t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e4eff3')),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,-1),.4,colors.HexColor('#c5d5dd'))]))
flow+=[t,Spacer(1,12)]
for n in notes:flow+=[Paragraph('• '+e(n),styles['BodyText']),Spacer(1,5)]
pdf=R/'instructor-agenda.pdf'
SimpleDocTemplate(str(pdf),pagesize=A4,leftMargin=36,rightMargin=36,topMargin=28,bottomMargin=28).build(flow)
assert len(PdfReader(pdf).pages)==1
css='body{font:18px/1.6 system-ui;max-width:1150px;margin:35px auto;padding:20px;color:#203b48}table{border-collapse:collapse;width:100%}td,th{padding:12px;border-bottom:1px solid #cad8df;text-align:left;vertical-align:top}th{background:#e5eff3}a{color:#175e79}@media print{body{font-size:10pt}.tools{display:none}}'
table='<table><thead><tr>'+''.join('<th>'+x+'</th>' for x in ['Elapsed','Time','Activity','Instructor focus'])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table>'
(R/'instructor-agenda.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Instructor agenda</title><style>'+css+'</style><p class="tools"><a href="../index.html">Master index</a> · <a href="instructor-agenda.pdf">PDF</a></p><h1>From paper to practical LLM use</h1><p>'+e(intro)+'</p>'+table+'<h2>Facilitation notes</h2><ul>'+''.join('<li>'+e(n)+'</li>' for n in notes)+'</ul></html>')
email="""Subject: Save the date: A hands-on look inside the AI tools we use

Hi everyone,

Curious about what happens behind a chatbot’s confident answer—and how to make better use of it?

Join us for a friendly, hands-on workshop exploring how language models are built, how scientific text can adapt their outputs, and what that means for your research and everyday AI use. We’ll start with a simple paper activity, then explore a visual app—no coding or advanced math needed.

You’ll leave with practical ways to judge AI-generated explanations, summaries and citations, and a clearer sense of when these tools help and when to check further.

When: [Date and time]
Where: [Location / joining link]
Please reserve two hours; we aim to finish a little early.

Bring your curiosity! [Add RSVP link or contact.]

Best,
[Name]
"""
(R/'calendar-invitation.txt').write_text(email)
(R/'calendar-invitation.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>Workshop invitation draft</title><style>'+css+'</style><h1>Calendar invitation draft</h1><pre style="white-space:pre-wrap;font:inherit">'+e(email)+'</pre></html>')
print('PASS: one-page agenda PDF, matching HTML and invitation drafts.')
