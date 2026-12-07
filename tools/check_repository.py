#!/usr/bin/env python3
"""Check repository links, Python syntax and required files.

python3 tools/check_repository.py --check
Uses Git's tracked and non-ignored file list. Also checks that large model files,
source article texts, participant responses and credentials are kept out of Git.
It does not run the application or train a model.
"""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote,urlsplit
import argparse,ast,json,re,subprocess,sys

ROOT=Path(__file__).resolve().parents[1]


def candidates():
    p=subprocess.run(['git','-C',str(ROOT),'ls-files','--cached','--others','--exclude-standard','-z'],capture_output=True,check=True)
    return sorted({v.decode() for v in p.stdout.split(b'\0') if v and (ROOT/v.decode()).is_file()})


class Links(HTMLParser):
    def __init__(self):super().__init__();self.values=[]
    def handle_starttag(self,tag,attrs):
        for key,value in attrs:
            if value and ((tag=='a' and key=='href') or (tag in ['img','script','iframe'] and key=='src') or (tag=='link' and key=='href')):self.values.append(value)


def check_repository():
    files=candidates();issues=[];html_count=0;markdown_count=0;link_count=0;syntax_count=0
    def issue(path,reason):issues.append({'path':path,'reason':reason})
    private_names={'workshop_evaluation_data.tsv','all-publications.txt','paragraph_ledger.json','training_blocks.json','wiki_retention.json'}
    private_exts={'.pt','.safetensors','.pem','.key','.doc','.docx'}
    author=re.compile('/'+'Users'+r'/[A-Za-z0-9_.-]+|[A-Z]:\\Users\\|file:'+'/{3}[A-Za-z]')
    path_patterns=['.cache/'+'codex-runtimes','18.227.'+'188.194']
    def check_link(path,url):
        nonlocal link_count
        parsed=urlsplit(url)
        if parsed.scheme or parsed.netloc or not parsed.path:return
        if path=='app/index.html' and parsed.path.startswith('/'):
            static={'/':'index.html','/lab.css':'lab.css','/lab.js':'lab.js','/publications.json':'publications.json'}
            if parsed.path in static and (ROOT/'app'/static[parsed.path]).is_file():return
            if parsed.path in ['/files/dataset-'+name+'.txt' for name in ['all','train','validation','test']]:
                expected='tiny/'+parsed.path.rsplit('/',1)[-1]
                manifest=json.loads((ROOT/'data/runtime-assets.json').read_text())
                if expected in {row['path'] for row in manifest['files']}:return
            issue(path,'Unknown application route: '+url);return
        target=(ROOT/path).parent/unquote(parsed.path)
        try:target.resolve().relative_to(ROOT.resolve())
        except ValueError:issue(path,'Local document link escapes public repository: '+url);return
        if not target.exists():issue(path,'Missing local link: '+url)
        link_count+=1
    for rel in files:
        p=ROOT/rel
        if p.suffix.lower() in private_exts or p.name in private_names:issue(rel,'Private/bulky source artifact should not be in Git candidates.')
        if p.suffix.lower()=='.pdf' and not (rel.startswith('workshop/') or rel.startswith('evaluation/instruments/')):issue(rel,'PDF outside curated teaching/instrument scope.')
        if p.stat().st_size>10*1024*1024:issue(rel,'File exceeds 10 MiB review threshold; move bulk artifacts to release storage.')
        if p.suffix.lower() not in ['.py','.js','.cjs','.r','.sh','.md','.html','.json','.txt','.yml','.cff']:continue
        text=p.read_text(encoding='utf-8')
        if p.suffix in ['.py','.js','.cjs','.R','.sh'] and (author.search(text) or any(x in text for x in path_patterns)):
            issue(rel,'Executable source contains an author/system-specific dependency.')
        if re.search(r'-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----',text):issue(rel,'Private-key marker found.')
        if p.suffix=='.py':
            try:ast.parse(text,filename=rel);syntax_count+=1
            except SyntaxError as e:issue(rel,'Python syntax: '+str(e))
        if p.suffix=='.html':
            parser=Links();parser.feed(text);html_count+=1
            for url in parser.values:check_link(rel,url)
        if p.suffix=='.md':
            markdown_count+=1
            stripped=re.sub(r'```.*?```','',text,flags=re.S)
            for url in re.findall(r'(?<!!)\[[^\]]*\]\(([^)]+)\)',stripped):check_link(rel,url.strip().strip('<>'))
    for rel in ['LICENSE','THIRD_PARTY_NOTICES.md','CITATION.cff','Dockerfile','.gitignore','licences/Apache-2.0.txt','licences/CDLA-Sharing-1.0.txt','workshop/materials-status.json']:
        if rel not in files:issue(rel,'Required repository file is absent.')
    status=json.loads((ROOT/'workshop/materials-status.json').read_text())
    if 'not yet evaluated' not in status['teaching_revision']['evaluation_status']:issue('workshop/materials-status.json','Missing revised-kit evaluation limitation.')
    return {'status':'PASS' if not issues else 'FAIL','scope':'Repository Python syntax, local document links, required files and selected file exclusions.',
            'candidate_files':len(files),'candidate_bytes':sum((ROOT/f).stat().st_size for f in files),
            'python_files_parsed':syntax_count,'html_files_checked':html_count,'markdown_files_checked':markdown_count,
            'local_file_links_checked':link_count,'issues':issues}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');p.add_argument('--output',type=Path,default=ROOT/'reports/repository-checks.json');args=p.parse_args()
    report=check_repository();args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    if args.check and report['status']!='PASS':raise SystemExit(1)


if __name__=='__main__':main()
