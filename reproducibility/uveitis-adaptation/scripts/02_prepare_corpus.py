#!/usr/bin/env python3
"""Format all14 supplied papers into page-traceable prose and frozen splits.
Example: python scripts/02_prepare_corpus.py
No generated summaries enter training. Skip publisher cover pages, bibliography
and repeated navigation/header lines; normalize known PDF ligatures and glyphs.
Keep prose >=25 words; omit numeric-heavy/table fragments and unknown glyphs.
Chunk long prose at sentence boundaries (~180 words; hard limit240). Union
near-duplicate chunks by6-word shingles/Jaccard>=.60 or containment>=.65 before assigning groups to
train80%/validation10%/test10% (also group any shared20-word run), seed42. Exact duplicate chunks retained once.
So what: checking text must not also be an identical/near-identical training
passage. Same-paper splits measure nearby-domain prediction, not new-paper
transfer. All14 papers contribute; page trace and exclusions remain inspectable.
"""
import json,re,subprocess,unicodedata,hashlib,random,collections,html
from pathlib import Path
from portable_paths import arguments
a=arguments(__doc__);R=a.work_dir;RAW=R/'data/raw'
if (R/'reports/training_provenance.json').exists():raise SystemExit('Prepared inputs are frozen after training starts; choose a new --work-dir.')
META=[
('P13',1990,'The mouse as a model of experimental autoimmune uveoretinitis (EAU)','Caspi RR et al.','10.3109/02713689008999438'),
('P08',2002,'Pertussis toxin alters the innate and the adaptive immune responses in a pertussis-dependent model of autoimmunity','Agarwal RK et al.; Caspi RR','10.1016/S0165-5728(02)00203-5'),
('P09',2002,'Th1 and Th2 responses in pathogenesis and regulation of experimental autoimmune uveoretinitis','Caspi RR','10.1080/08830180212063'),
('P10',2002,'Genetic control of susceptibility in clinical and experimental uveitis','Pennesi G; Caspi RR','10.1080/08830180212059'),
('P07',2003,'Methimazole protects from experimental autoimmune uveitis (EAU) by inhibiting antigen presenting cell function and reducing antigen priming','Wang P et al.; Caspi RR','10.1189/jlb.0102047'),
('P05',2003,'A humanized model of experimental autoimmune uveitis in HLA class II transgenic mice','Pennesi G et al.; Caspi RR','10.1172/JCI200315155'),
('P04',2003,'Experimental Autoimmune Uveoretinitis in the Rat and Mouse','Caspi RR','10.1002/0471142735.im1506s53'),
('P06',2003,'Regulation, Counter-Regulation, and Immunotherapy of Autoimmune Responses to Immunologically Privileged Retinal Antigens','Caspi RR',''),
('P03',2003,'Dissociating the Enhancing and Inhibitory Effects of Pertussis Toxin on Autoimmune Disease','Su SB et al.; Caspi RR',''),
('P01',2003,'Interphotoreceptor retinoid-binding protein (IRBP)-deficient C57BL/6 mice have enhanced immunological and immunopathogenic responses to IRBP and an altered recognition of IRBP epitopes','Avichezer D et al.; Caspi RR','10.1016/j.jaut.2003.08.004'),
('P02',2003,'TGF-beta Inhibits Activation and Uveitogenicity of Primary but Not of Fully Polarized Retinal Antigen-Specific Memory-Effector T Cells','Xu H et al.; Caspi RR','10.1167/iovs.02-0843'),
('P14',2008,'Mouse Models of Experimental Autoimmune Uveitis','Caspi RR et al.','10.1159/000119871'),
('P12',2012,'Rodent Models of Experimental Autoimmune Uveitis','Agarwal RK; Silver PB; Caspi RR','10.1007/978-1-60761-720-4_22'),
('P11',2015,'Mouse Models of Experimental Autoimmune Uveitis: Comparative Analysis of Adjuvant-induced vs Spontaneous Models of Uveitis','Chen J et al.; Caspi RR','10.2174/1566524015666150731100318')]
# Known extraction substitutions; retain original raw text for comparison.
REPLACE={'␣':'α','⫽':'=','⬍':'<','⬃':'~','␤':'β','␥':'γ','␮':'μ','⫹':'+','ⴙ':'+','⫺':'−','⫻':'×','⫾':'±','䡠':' · ','®':'fi','²':'2','\u00ad':'','\x01':'−','\x02':'α','':'D'}
START={'P01':'Experimental autoimmune uveitis (EAU) and pinealitis','P02':'PURPOSE.','P03':'Pertussis toxin (PT) has both','P04':'Experimental autoimmune uveoretinitis (EAU) in rats and mice','P05':'Experimental autoimmune uveitis (EAU) is a disease','P06':'Our interests revolve','P07':'Abstract:','P08':'Pertussis toxin (PTX) is used','P09':'Experimental autoimmune uveoretinitis (EAU) in animals','P10':'Genetic association of some','P11':'Mouse models of experimental autoimmune uveitis (EAU) mimic','P12':'The model of experimental autoimmune uveitis (EAU) in mice','P13':'An EAU model has been developed','P14':'The mouse model of experimental autoimmune uveitis, induced'}
BAD=re.compile(r'Downloaded from|Author Manuscript|Author manuscript;|All rights reserved|Copyright|Published in final|Correspondence:|Corresponding author|E-mail|rcaspi@|Tel\.:|Telephone|Fax|Submitted for|Received for publication|Received \d|accepted \d|Published by Elsevier|doi:|www\.|http[s:]|Full Terms|View related|Article views|Citing articles|First published:|VIEW METRICS|SEARCH BY|^Back$|^Advertisement$|^CP EDUCATIONAL$|^FOR AUTHORS$|^ABOUT CP$|^SPECIAL COLLECTIONS$|^SUBJECT$|^TECHNIQUE$|^MATERIALS$|^NEWEST$|^PROTOCOLS$|^Full Access$|^Page \d+$|^\d+$|^NIH|^HHS|^Caspi et al\.$|^Agarwal et al\.$|^Chen et al\.$|^Pennesi et al\.$|Journal of Autoimmunity \d|Journal of Neuroimmunology \d|Journal of Leukocyte Biology|^Volume \d|^April 2003$|^September 2003$|^November 2003$|^The Journal of Immunology$|^IOVS, |^Invest Ophthalmol|^Ophthalmic Res\.|^Methods Mol Biol\.|^Curr Mol Med\.|^IR27-|^\d+/\d+/\d+ \d|^Humana Press|^0257|^0896|^0022|^0883')
def norm(s):
 for a,b in REPLACE.items():s=s.replace(a,b)
 s=unicodedata.normalize('NFKC',s)
 s=s.replace('IFN-−','IFN-γ').replace('interferon-−','interferon-γ')
 s=re.sub(r'([A-Za-z])-[ \t]*\n([a-z])',r'\1\2',s)
 return s
def words(s):return re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)*",s.lower())
def shingle(s):
 w=words(s);return {tuple(w[i:i+6]) for i in range(len(w)-5)}
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
records=[];excluded=[];pubs=[]
for key,year,title,authors,doi in META:
 pages=(RAW/(f'{key}.ocr.txt' if key=='P13' else f'{key}.txt')).read_text().split('\f');usable=[];started=False;stopped=False
 # P03 default extractor puts the full-width abstract AFTER the two columns.
 # Re-extract page2 as top abstract, left body, right body; exclude small footnotes.
 if key=='P03':
  sections=[]
  for x,y,w,h in [(50,169,505,105),(50,278,252,337),(309,278,245,461)]:
   sections.append(subprocess.check_output(['pdftotext','-f','2','-l','2','-r','72','-x',str(x),'-y',str(y),'-W',str(w),'-H',str(h),str(R/'sources'/f'{key}.pdf'),'-'],text=True).replace('\f',''))
  pages[1]='\n\n'.join(sections)
 for pi,page in enumerate(pages,1):
  if stopped:break
  if not page.strip():continue
  if key in ['P03','P09','P10','P13'] and pi==1:continue
  # Preserve paragraph gaps; remove nuisance lines before joining lines.
  text=norm(page)
  lines=[]
  for line in text.splitlines():
   line=line.strip()
   if BAD.search(line) or any(0xE000<=ord(c)<=0xF8FF for c in line):
    if line:excluded.append({'paper':key,'page':pi,'reason':'header/navigation/metadata line','text':line})
    continue
   lines.append(line)
  text='\n'.join(lines)
  if not started:
   marker=norm(START[key]);flat=re.sub(r'\s+',' ',text);pos=flat.find(re.sub(r'\s+',' ',marker))
   if pos<0:
    # Most markers are one line; fallback to a conservative shorter phrase.
    pos=text.find(marker[:25])
    if pos<0:continue
    text=text[pos:]
   else:
    # Find marker in original whitespace without losing paragraph boundaries.
    m=re.search(r'\s+'.join(map(re.escape,marker.split())),text)
    if m:text=text[m.start():]
    else:text=flat[pos:]
   started=True
  # Bibliography/acknowledgments are not scientific prose training targets.
  m=re.search(r'(?im)^\s*(?:References|Acknowledgments|Acknowledgment|ACKNOWLEDGEMENTS|Literature Cited)\s*$',text)
  if m:excluded.append({'paper':key,'page':pi,'reason':'bibliography and following matter','text':text[m.start():]});text=text[:m.start()];stopped=True
  for para in re.split(r'\n\s*\n',text):
   para=re.sub(r'\s+',' ',para).strip()
   if not para:continue
   reason=None
   if len(words(para))<25:reason='short heading/table/caption fragment (<25 word units)'
   elif re.search(r'[\x00-\x08\x0b\x0e-\x1f�]|\(cid:\d+\)',para):reason='unresolved extraction glyph'
   elif sum(bool(re.search(r'\d',t)) for t in para.split())/len(para.split())>.28:reason='numeric-heavy fragment (>28% tokens contain digits)'
   elif sum(len(t)==1 for t in words(para))/max(1,len(words(para)))>.35:reason='unusable spaced OCR (>35% single-letter words)'
   elif re.search(r'costs of publication|page charge|Address correspondence|CORRESPONDING AUTHOR|Library user|Consulting, Inc\.|Present address:',para,re.I):reason='publication metadata block'
   if reason:excluded.append({'paper':key,'page':pi,'reason':reason,'text':para});continue
   # Large extracted blocks broken at sentence boundaries; no sentences invented.
   sentences=re.split(r'(?<=[.!?])\s+(?=[A-Z])',para);chunks=[];part=''
   for sent in sentences:
    if len(words(part+' '+sent))>180 and part:chunks.append(part);part=''
    part=(part+' '+sent).strip()
   if part:chunks.append(part)
   for part in chunks:
    tokens=part.split()
    for offset in range(0,len(tokens),240):
     chunk=' '.join(tokens[offset:offset+240])
     if len(words(chunk))<25:excluded.append({'paper':key,'page':pi,'reason':'short chunk remainder','text':chunk});continue
     usable.append({'paper':key,'page':pi,'text':chunk,'words':len(words(chunk))})
 if not usable:raise ValueError('No usable text '+key)
 (R/'data/organized').mkdir(parents=True,exist_ok=True)
 (R/'data/organized'/f'{key}.txt').write_text(title+'\n'+authors+f' ({year})\n\n'+'\n\n'.join(r['text'] for r in usable)+'\n')
 pubs.append({'id':key,'year':year,'title':title,'authors':authors,'doi':doi,'chunks_before_dedup':len(usable),'characters_before_dedup':sum(len(r['text']) for r in usable),'notes':'Cover and article DOI differ; cover DOI recorded, discrepancy preserved in raw source.' if key in ['P09','P10'] else ''});records.extend(usable)
# Exact dedup across papers, preserve occurrence provenance.
unique=[];seen={}
for r in records:
 k=' '.join(words(r['text']))
 if k in seen:unique[seen[k]]['also_at'].append({'paper':r['paper'],'page':r['page']});excluded.append({**r,'reason':'exact duplicate chunk'})
 else:seen[k]=len(unique);unique.append({**r,'id':f'C{len(unique):05d}','also_at':[]})
parent=list(range(len(unique)))
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
inverted=collections.defaultdict(list);sets=[];pairs=[]
for i,r in enumerate(unique):
 sh=shingle(r['text']);candidate=collections.Counter(j for s in sh for j in inverted[s])
 for j,intersection in candidate.items():
  jac=intersection/(len(sh)+len(sets[j])-intersection)
  if jac>=.60 or intersection/max(1,min(len(sh),len(sets[j])))>=.65:parent[find(i)]=find(j);pairs.append([unique[j]['id'],r['id'],jac])
 for s in sh:inverted[s].append(i)
 sets.append(sh)
# Independent audit found sentence copies straddling chunk boundaries. Group ANY
# shared contiguous20 normalized word units, in addition to near-chunk matching.
seen20={}
for i,r in enumerate(unique):
 w=words(r['text'])
 for pos in range(len(w)-19):
  sig=tuple(w[pos:pos+20])
  if sig in seen20:
   j=seen20[sig]
   if find(i)!=find(j):parent[find(i)]=find(j);pairs.append([unique[j]['id'],r['id'],'shared20word-run'])
  else:seen20[sig]=i
groups=collections.defaultdict(list)
for i in range(len(unique)):groups[find(i)].append(i)
# Shuffle connected components, assign to split with seeded probability.
rng=random.Random(42)
for group,items in sorted(groups.items()):
 u=rng.random();split='train' if u<.8 else 'validation' if u<.9 else 'test'
 for i in items:unique[i].update(group=group,split=split)
write(R/'publications.json',pubs);write(R/'data/paragraph_ledger.json',unique);write(R/'data/exclusions.json',excluded);write(R/'data/near_duplicate_pairs.json',pairs)
for split in ['train','validation','test']:
 (R/'data'/f'{split}.txt').write_text('\n\n'.join(r['text'] for r in unique if r['split']==split)+'\n')
(R/'data/all-publications.txt').write_text('\n\n'.join(f"{p['title']} ({p['year']})\n\n"+'\n\n'.join(r['text'] for r in unique if r['paper']==p['id']) for p in pubs)+'\n')
(R/'data/uveitis-example.txt').write_text('\n\n'.join(r['text'] for r in unique if r['paper']=='P14' and r['split']=='train')+'\n')
summary={'supplied_pdfs':14,'used_papers':len(pubs),'raw_characters':sum(r['extracted_characters'] for r in json.loads((R/'inventory.json').read_text())),'chunks_before_dedup':len(records),'unique_chunks':len(unique),'near_pairs':len(pairs),'splits':{s:{'chunks':sum(r['split']==s for r in unique),'characters':sum(len(r['text']) for r in unique if r['split']==s)} for s in ['train','validation','test']},'exclusions_by_reason':dict(collections.Counter(r['reason'] for r in excluded))}
write(R/'reports/preparation.json',summary);print(json.dumps(summary,indent=2))
