"""Build matching PDF/HTML workshop resources. Python + ReportLab + pypdf.
Content is shared across formats. PDF internal links resolve relative to this folder.
No participant records, model weights or existing questionnaire files are changed.
"""
from pathlib import Path
from html import escape as esc
import json,csv,zipfile
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader
R=Path(__file__).resolve().parent
docs=[]
def doc(slug,title,intro,sections):docs.append(dict(slug=slug,title=title,intro=intro,sections=sections))
doc('instructor-run-sheet','Instructor run sheet','Suggested 100-minute workshop for adults new to the technology. Adjust the duration after a rehearsal; the timings below are a facilitation plan, not measured delivery times.',[
('Prepare before arrival',[
'Print the six-page first-example packet and two-page questionnaire per participant. Keep the instructor key separate; prepare the second-stretch key and full-story model card for later.',
'Open the main app, both calculators and the master index. Test the stored tiny model and the SmolLM2-360M base/fine-tuned comparison. Use saved fine-tuning results if a live run would exceed the session.',
'Assign a session ID and material version. Keep the answer key out of participant materials until questionnaires are collected. Explain voluntary evaluation participation using institution-approved wording.']),
('0-8 minutes | Opening questionnaire',[
'Distribute the unchanged participant questionnaire without announcing a before/after comparison. Do not misrepresent the purpose of research or omit any information required by the approved consent process.',
'Ask participants to choose a random six-digit number, keep it on a personal slip, and repeat it on both pages. Collect the sheets before instruction; provide no answer feedback yet.']),
('8-35 minutes | Build the first paper example',[
'Use the introduction and five cards: starting numbers; attention and mixing; output scores; probabilities and the known answer; weight update.',
'Facilitator prompt: “What gets saved, and what is calculated only for this input?” Expected: shared model numbers are saved; attention shares, summary and scores are temporary.',
'Use Calculator A for attention and B for three-candidate probabilities. Preserve the agreed rounded hand track: summary 2.74; updated output weights time 0.40002, little 0.33286, store -0.13288.',
'Let participants calculate individually or in pairs. Do not describe a model as a stored row for each stretch.']),
('35-45 minutes | Second example and the bridge',[
'Show the completed there was a → little example. Its starting output weights are the first example’s saved weights.',
'Use the bridge sheet: one-number paper arithmetic illustrates only part of a transformer. The real app uses learned multi-number representations, four layers and four heads per layer.']),
('45-65 minutes | Learning Lab',[
'Walk through the story, pieces, numbers, practice, learning, saved model and generation stages. Ask learners to predict what changes before advancing.',
'At generation, identify input pieces, temporary attention, output probabilities and the selected token. Show that inference uses the saved layers and heads without updating their weights.',
'Compare a repeatable highest-score choice with sampling. Explain that a next-token probability is not a factual-confidence score.']),
('65-83 minutes | Fine-tuning and the larger model',[
'Show the tiny original and fine-tuned model with the same sentence beginning. Then show the prepared SmolLM2-360M base and uveitis-adapted versions.',
'Use the supplied uveitis completion examples. Keep the input and selection settings equal when comparing models; do not promise that every input improves.',
'Explain: fine-tuning changes saved numbers; an earlier passage changes current input. Larger models may produce more fluent text, but reliability must be checked against evidence.']),
('83-100 minutes | Apply, reflect and collect',[
'Ask participants for a useful scientific use case and a concrete checking plan. Distribute a fresh questionnaire and request the same anonymous number.',
'Collect responses before revealing answers. Give the take-home sheet and resource links; invite a voluntary 2-4-week follow-up if approved and feasible.',
'Record actual timings, attendance, interruptions and deviations. Follow-up contact details, if collected, must be stored separately from anonymous responses.'])
])
doc('paper-to-model-bridge','From paper arithmetic to the real model','Use this sheet immediately after the paper exercise. The shared idea is: input → numerical calculations → next-piece scores → comparison with the known answer → shared-weight adjustment.',[
('What carries over',[
'A token is a reusable text piece: the paper exercise uses words and punctuation; an app tokenizer can also split a word into smaller parts.',
'An attention share says how much of a visible token’s value enters a mixture. It is not that word’s chance of being the next word.',
'A summary is a temporary numerical pattern for the current input. Output weights convert that pattern into candidate scores, and softmax converts scores into probabilities.',
'Training compares those probabilities with the actual next piece and changes shared weights. Inference runs the calculations using saved weights without updating them.']),
('Paper → tiny Learning Lab',[
'One number per piece → 128 adjustable numbers per token, plus position information. 128 is a chosen pattern width, not a layer count.',
'One simplified attention calculation → four attention heads within each of four sequential layers. Heads work in parallel within a layer; layers pass updated patterns onward.',
'Fixed token numbers and Q/K calculations → token patterns and many processing weights learned during the original training run.',
'Three candidates for the hand calculation → every tokenizer entry is scored in the actual app. The separate full-story paper exercise has 93 candidates and therefore different probabilities.',
'Only output weights change on paper → a real training procedure can update many parameter groups. An adaptation method may instead update a selected subset.']),
('What is stored and what is temporary',[
'Stored: reusable numerical parameters, including token patterns and processing/output weights. The model file does not need one explicit row per training stretch.',
'Temporary: this input’s attention shares, updated token patterns, logits and probabilities. Later inputs generate new temporary results using the same saved parameters.',
'Training data can still influence memorized output; absence of an explicit sentence table does not mean memorization is impossible.']),
('An important limit of our paper model',[
'With positive one-number summaries and score = summary × output weight, the same candidate ranks first for every input. Percentages can change without changing that ranking.',
'This fixed scalar attention also cannot distinguish every change in word order. Do not use it as evidence that the toy model captured the story’s grammar.',
'The paper activity teaches a visible calculation and a shared-weight update. The real transformer adds the representational capacity and processing needed for richer input-dependent behavior.']),
('Ask learners to explain the bridge',[
'“If I change the input, which values change immediately?” Temporary calculations.',
'“If I train on another example, what carries forward?” Updated shared weights.',
'“Does the model skip its attention heads during inference?” No: layers and attention heads also run during inference.'])
])
doc('participant-checklist','Participant materials and access checklist','Print one checklist per table or use the HTML version on a device.',[
('Bring or receive',[
'[ ] Pencil, eraser and a small slip for keeping your anonymous number.',
'[ ] Introduction plus five first-example activity cards.',
'[ ] Two-page questionnaire, supplied when requested by the instructor.',
'[ ] Device with a browser and access to the calculator; sharing a device is fine.',
'[ ] Second-example worked sheet and full-story model card when the instructor introduces them.']),
('Open the right tool',[
'First-example calculator: use Calculator A for mixing shares and Calculator B for time/little/store probabilities.',
'Full-story inference calculator: use it with the 93-candidate model card and Ben came across worksheet. It is a different calculation scope.',
'Main app: The Next Word Lab at http://127.0.0.1:8765/ on the host computer. On another participant’s device, 127.0.0.1 refers to that device, not the instructor’s computer.',
'For shared access, the instructor must provide a tested hosted or local-network URL. Download the standalone HTML calculators beforehand if working offline.']),
('While calculating',[
'[ ] Keep attention shares separate from next-token probabilities.',
'[ ] Copy the latest saved weights before the next training example.',
'[ ] Use the worksheet’s stated rounding convention.',
'[ ] Ask which numbers are stored and which are temporary.']),
('Before leaving',[
'[ ] Keep your anonymous-number slip if you want your later responses matched.',
'[ ] Save the take-home sheet and workshop resource links.',
'[ ] Identify one useful application and one specific way you will check its results.'])
])
doc('technical-rehearsal','Technical rehearsal and backup plan','Run the complete workshop sequence on the delivery hardware before participants arrive. Record results rather than assuming a demonstration will be instant.',[
('Rehearsal checklist',[
'[ ] Start the app and confirm that the story, model checkpoints and all Learning Lab stages load.',
'[ ] Enter the first example in the training calculator; confirm the hand track gives summary 2.74.',
'[ ] Check both fine-tuned and original tiny-model completion panels.',
'[ ] Confirm the SmolLM2-360M base and uveitis-adapted models load; test the chosen example completions at identical settings.',
'[ ] Measure first-request load time, next-token latency and the time for 12 pieces. Record hardware and software versions.',
'[ ] If demonstrating live fine-tuning, use a small approved example, measure its runtime, and verify that it saves a separate version.',
'[ ] Test projection readability, printing scale, downloaded HTML calculators and the actual participant access URL.']),
('Prepared demonstration record',[
'For each comparison, record: model/version, input text, temperature, seed when applicable, date, hardware, result and elapsed time.',
'Save exact output text alongside screenshots. Include a less successful example so the demonstration is not mistaken for a guarantee.',
'Do not replace measured outputs with invented “better” text. Label precomputed outputs as saved demonstrations.']),
('If the live app is slow or unavailable',[
'Use downloaded calculators and printed model cards for the paper calculation.',
'Show saved screenshots or recorded output for the Learning Lab and model comparison. State that the computation was run earlier.',
'Skip waiting for fine-tuning; use the stored adapted model and training record to explain what changed.',
'Log the interruption and affected activities so workshop outcomes can be interpreted accurately.']),
('Connectivity and local access',[
'Static HTML calculators can open directly from a downloaded file. The main app requires its Python server and model dependencies.',
'A participant cannot reach the instructor’s app by opening 127.0.0.1 on their own device. Test the intended distribution method in advance.',
'Avoid uploading private manuscripts or identifiable research data to unapproved services during the workshop.'])
])
doc('evaluation-scoring-guide','Evaluation administration and scoring guide','Instructor/researcher copy. The participant questionnaire stays neutral about assessment timing; its eight multiple-choice items and two written responses remain unchanged.',[
('Administration and matching',[
'Use the same questionnaire, question order, instructions and time allowance at each administration. Collect the initial questionnaire before teaching and reveal answers only after the final in-session collection.',
'Ask participants to retain their random six-digit number on a personal slip and reuse it. Do not derive it from a birth date, phone number or name.',
'Internally record session ID and collection stage. If codes are missing, duplicated or ambiguous, do not guess matches. Keep unmatched responses for clearly labeled descriptive summaries.',
'Use the recording template with one row per completed questionnaire. Keep consent and any follow-up contact information separately.']),
('Multiple-choice scoring',[
'Key: Q1 B; Q2 C; Q3 D; Q4 A; Q5 B; Q6 C; Q7 D; Q8 A.',
'Score each correct response 1 and each incorrect or Not sure response 0. Record blank and multiple-mark responses separately; prespecify scoring them as 0 for the primary eight-item score.',
'The primary score ranges from 0 to 8. Do not count the eight answers as eight independent participants.',
'Report Not sure, blank and incorrect response rates separately so a score gain can be interpreted.']),
('Written response rubric | Question 9',[
'Score each dimension 0, 1 or 2; total 0-6. Use: proposes a specific feasible task (0 absent/unsuitable; 1 broad; 2 concrete and appropriate).',
'Verification: 0 no checking; 1 vague “check it”; 2 a relevant check such as reading source evidence or testing code on known cases.',
'Decision criteria: 0 unconditional acceptance/rejection; 1 general caution; 2 clear reasons to accept, revise or reject based on evidence, stakes or errors.',
'Example of strong reasoning: use AI to draft a literature summary, verify claims against the papers and revise statements that overstate the evidence.']),
('Written response rubric | Question 10',[
'Score each dimension 0, 1 or 2; total 0-6. Distinction: 0 equates fluency with accuracy; 1 says they differ; 2 explains why terminology alone is not factual validation.',
'Evaluation evidence: 0 no relevant test; 1 requests generic checking; 2 proposes independent questions/passages not used for fine-tuning with a reliable reference or expert adjudication.',
'Comparison and limits: 0 assumes success; 1 compares examples informally; 2 compares original/adapted models under matched conditions and records errors, omissions or uncertainty.',
'Do not require these exact words. Reward sound reasoning expressed in plain language. Short responses can earn full credit.']),
('Reviewer procedure',[
'Freeze the rubric before analyzing outcomes. Two reviewers independently score responses presented in shuffled order without collection-stage labels.',
'Discuss a few separate practice responses first. Record each reviewer’s original scores, agreement and the final adjudicated score; resolve differences consistently.',
'Treat the written scores as secondary outcomes; report themes with de-identified quotations and include contradictory or unchanged views.']),
('Minimal analysis plan',[
'Prespecify the primary outcome as the within-person change in the 0-8 score. Report paired sample size, initial/final means, mean change and a participant-level 95% confidence interval.',
'Inspect the score-change distribution and choose a suitable paired analysis before looking for significance. A statistician can specify an appropriate interval/test for small or highly skewed samples.',
'Report missing and unmatched responses, code collisions and attendance. Describe gains as observed changes after the workshop, not proof of a causal effect.',
'Keep item-level analyses exploratory; account for multiple tests if inferential tests are reported. Use a delayed collection, if feasible, to describe retention.'])
])
doc('participant-take-home','Using LLMs: a take-home guide','A language model produces text through numerical calculations using patterns established during training. Useful output and factual correctness are different things.',[
('The calculation in one line',[
'Text pieces → numerical patterns → attention and processing layers → next-piece scores → probabilities → selected piece; repeat to continue the text.',
'Training changes shared weights after prediction errors. Inference uses those saved weights. Fine-tuning continues adjustment using additional material.',
'An earlier passage is input available for the current calculation; supplying it does not by itself demonstrate that saved weights were changed.']),
('Useful starting points',[
'Draft or reorganize text you can assess; explain unfamiliar terminology; suggest alternatives; generate code that you can test.',
'For scientific work, use outputs as proposals to examine, not evidence that a claim is established. Match checking effort to the consequences of an error.']),
('Before relying on a result',[
'Check that cited sources actually exist and support the specific claim.',
'Compare summaries with the source, especially limitations, species, study design and uncertainty.',
'Test code and calculations against known cases; inspect assumptions and failures.',
'Check the rules governing storage and use of sensitive data before submitting it to a service.']),
('What output does not prove',[
'Fluency does not establish truth. Repetition does not create independent evidence.',
'A next-token percentage is not the probability that a scientific statement is correct.',
'A larger model or specialist fine-tuning may improve performance, but neither guarantees the right answer.',
'No exact text match in the training data does not establish that the underlying idea is new.']),
('Keep exploring',[
'Start with the master index in the project folder for the paper cards, calculators and model records.',
'The main app is at http://127.0.0.1:8765/ when its server runs on your computer. Ask the instructor for a shareable URL if using another device.',
'Try changing the input and selection settings. Ask: what changed in the input, what changed in the calculation, and did any saved weights change?'])
])
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyCustom',fontName='Helvetica',fontSize=10.3,leading=14,spaceAfter=7,textColor=colors.HexColor('#203b48')))
styles.add(ParagraphStyle(name='HeadCustom',fontName='Helvetica-Bold',fontSize=13,leading=17,spaceBefore=12,spaceAfter=7,textColor=colors.HexColor('#25647b')))
styles['Title'].fontName='Helvetica-Bold';styles['Title'].fontSize=23;styles['Title'].leading=28
def footer(c,d):
 c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#536b77'));c.drawString(36,23,'Transformer-in-Paper | Workshop support | 9 November 2026');c.drawRightString(A4[0]-36,23,str(d.page))
css='body{font:18px/1.6 system-ui;color:#203b48;max-width:980px;margin:35px auto;padding:24px}h1{line-height:1.2}h2{color:#25647b;font-size:23px;margin-top:30px}a{color:#175e79}li{margin:9px 0}.tools{padding:15px;background:#edf3f6}button{font:inherit}@media print{body{font-size:11pt;margin:0}.tools{display:none}h2{break-after:avoid}li{break-inside:avoid}}'
for d in docs:
 flow=[Paragraph(esc(d['title']),styles['Title']),Paragraph(esc(d['intro']),styles['BodyCustom'])]
 body=[]
 for title,items in d['sections']:
  flow.append(Paragraph(esc(title),styles['HeadCustom']))
  body.append('<h2>'+esc(title)+'</h2><ul>')
  for item in items:
   flow.append(Paragraph('• '+esc(item),styles['BodyCustom']))
   body.append('<li>'+esc(item)+'</li>')
  body.append('</ul>')
 if d['slug']=='paper-to-model-bridge':
  for f in flow:
   if isinstance(f,Paragraph):
    st=ParagraphStyle('compact',parent=f.style)
    if f.style.name=='BodyCustom':st.fontSize=9;st.leading=11.3;st.spaceAfter=5
    if f.style.name=='HeadCustom':st.spaceBefore=8;st.spaceAfter=5;st.fontSize=12;st.leading=14
    f.style=st
 SimpleDocTemplate(str(R/(d['slug']+'.pdf')),pagesize=A4,rightMargin=38,leftMargin=38,topMargin=34,bottomMargin=42).build(flow,onFirstPage=footer,onLaterPages=footer)
 (R/(d['slug']+'.html')).write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(d['title'])+'</title><style>'+css+'</style><div class="tools"><a href="index.html">Support pack</a> · <a href="'+d['slug']+'.pdf">Download PDF</a> · <button onclick="print()">Print</button></div><h1>'+esc(d['title'])+'</h1><p>'+esc(d['intro'])+'</p>'+''.join(body)+'</html>')
 print(d['slug'],len(PdfReader(R/(d['slug']+'.pdf')).pages),'pages')
with (R/'evaluation-recording-template.csv').open('w') as f:
 fields=['session_id','anonymous_code','stage','q1','q2','q3','q4','q5','q6','q7','q8','mcq_total_0_8','q9_text','q10_text','rater1_q9_0_6','rater2_q9_0_6','final_q9_0_6','rater1_q10_0_6','rater2_q10_0_6','final_q10_0_6','matching_status','notes']
 w=csv.writer(f);w.writerow(fields)
(R/'resources.json').write_text(json.dumps(docs,indent=2))
links=''.join('<li><b>'+esc(d['title'])+'</b> · <a href="'+d['slug']+'.html">HTML</a> · <a href="'+d['slug']+'.pdf">PDF</a><p>'+esc(d['intro'])+'</p></li>' for d in docs)
(R/'index.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Workshop support pack</title><style>'+css+'</style><h1>Workshop support pack</h1><p>Matching printable and browser resources. Scoring and publication documents are instructor/researcher materials.</p><p><a href="../index.html">Master index</a> · <a href="workshop-support-pack.zip">Download complete pack</a> · <a href="evaluation-recording-template.csv">Evaluation recording template (CSV)</a> · <a href="../workshop-evaluation/workshop-questionnaire.pdf">Existing participant questionnaire</a></p><ol>'+links+'</ol></html>')
with zipfile.ZipFile(R/'workshop-support-pack.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(R.iterdir()):
  if p.is_file() and p.suffix in {'.pdf','.html','.py','.json','.csv'}:z.write(p,'workshop-support/'+p.name)
 z.write(R.parent/'workshop-evaluation/workshop-questionnaire.pdf','workshop-evaluation/workshop-questionnaire.pdf')
 z.writestr('index.html','<!doctype html><a href=workshop-support/index.html>Open workshop support pack</a>')
print('Built 7 PDF/HTML pairs, support index and recording template.')
