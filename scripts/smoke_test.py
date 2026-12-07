"""Read-only endpoint parity checks: python scripts/02_smoke_test.py URL [--large].
Tests real model outputs; no Gemini calls, model deletion or training.
Authenticated Cloud Run: use gcloud run services proxy, then test its localhost URL.
"""
import argparse,json,urllib.request,urllib.error
def main():
 p=argparse.ArgumentParser();p.add_argument('url');p.add_argument('--large',action='store_true');args=p.parse_args()
 root=args.url.rstrip('/');results=[]
 def request(path,data=None):
  req=urllib.request.Request(root+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=1200) as r:return json.load(r)
  except urllib.error.HTTPError as e:raise RuntimeError(str(e)+' '+e.read().decode()) from e
 def check(name,predicate):
  if not predicate:raise AssertionError(name)
  results.append(name);print('PASS:',name)
 check('Health',request('/healthz')['status']=='ok')
 info=request('/api/lab/info');check('Tiny config and checkpoints',info['parameters']==1088256 and 0 in info['steps'] and 10000 in info['steps'])
 snap=request('/api/lab/snapshot',{'checkpoint':0});check('Checkpoint snapshot is real',isinstance(snap,dict) and bool(snap))
 d=request('/api/lab/predict',{'prompt':'Once upon a','checkpoint':10000,'temperature':0,'seed':42,'draw_index':0})
 check('Tiny real next-token prediction',d['chosen']['id']>=0 and len(d['top'])==6)
 d2=request('/api/lab/predict',{'prompt':'Once upon a','checkpoint':10000,'temperature':0,'seed':42,'draw_index':0})
 check('Greedy repeatable result',d['chosen']==d2['chosen'])
 meta=request('/api/lab/smollm-info');check('Correct uveitis adapter',meta['selected_pass']==6 and len(meta['publications'])==14)
 check('Saved model list available',isinstance(request('/api/lab/saved-models'),list))
 if args.large:
  for variant in ['base','uveitis']:
   out=request('/api/lab/smollm-predict',{'prompt':'Experimental autoimmune uveitis is','variant':variant,'generated_ids':[],'temperature':0})
   check('Real SmolLM '+variant,out['vocab']==49152 and out['reading']>0 and len(out['top'])==6)
 print(json.dumps({'checks':results,'status':'PASS'},indent=2))
if __name__=='__main__':main()
