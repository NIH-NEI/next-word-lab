"""Serialize offline calls to a persistent inference worker in its own environment."""
import json,subprocess,threading,atexit,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
LOCK=threading.Lock();WORKER=None;LOG=None

def smollm_predict(data):
 global WORKER,LOG
 with LOCK:
  if WORKER is None or WORKER.poll() is not None:
   python=Path(os.environ.get('SMOLLM_PYTHON',sys.executable))
   if not python.exists():raise ValueError('SmolLM research environment is missing. See SMOLLM2_NOTES.txt.')
   LOG=open(Path(os.environ.get('WORKER_LOG','/tmp/smollm-worker.log')),'a')
   WORKER=subprocess.Popen([str(python),str(ROOT/'smollm_worker.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=LOG,text=True,bufsize=1)
  WORKER.stdin.write(json.dumps(data)+'\n');WORKER.stdin.flush();line=WORKER.stdout.readline()
  if not line:raise RuntimeError('SmolLM worker stopped. See smollm-worker.log.')
  result=json.loads(line)
  if 'error' in result:raise ValueError(result['error'])
  return result

def close():
 if WORKER is not None and WORKER.poll() is None:WORKER.terminate()
atexit.register(close)
