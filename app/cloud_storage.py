"""Optional Cloud Storage persistence for a SINGLE trusted workshop workspace.
No bucket: use local directory (durable only with a persistent Docker volume).
Bucket: immutable model/source uploads, metadata last as a completion marker.
This is not per-user authorization and does not persist in-progress optimizer jobs.
"""
import os,re,json
from pathlib import Path
BUCKET=os.environ.get('WORKSPACE_BUCKET','')
PREFIX=os.environ.get('WORKSPACE_PREFIX','next-word-lab/instructor').strip('/')
FILES=('model.pt','source.txt','metadata.json')
def _bucket():
 from google.cloud import storage
 return storage.Client().bucket(BUCKET)
def restore_workspace(root):
 root=Path(root);root.mkdir(parents=True,exist_ok=True)
 if not BUCKET:return
 bucket=_bucket()
 # A metadata object marks a completely uploaded model.
 for obj in bucket.list_blobs(prefix=PREFIX+'/'):
  relative=obj.name.removeprefix(PREFIX+'/').split('/')
  if len(relative)!=2 or relative[1]!='metadata.json' or not re.fullmatch(r'[a-f0-9]{12}',relative[0]):continue
  model_id=relative[0];folder=root/model_id;folder.mkdir(exist_ok=True)
  for filename in FILES:
   bucket.blob(f'{PREFIX}/{model_id}/{filename}').download_to_filename(str(folder/filename))
def persist_saved_model(folder):
 if not BUCKET:return
 folder=Path(folder)
 if not re.fullmatch(r'[a-f0-9]{12}',folder.name):raise ValueError('Invalid model ID')
 bucket=_bucket()
 for filename in FILES:
  bucket.blob(f'{PREFIX}/{folder.name}/{filename}').upload_from_filename(str(folder/filename))
def delete_persisted_model(model_id):
 if not BUCKET:return
 if not re.fullmatch(r'[a-f0-9]{12}',model_id):raise ValueError('Invalid model ID')
 from google.api_core.exceptions import NotFound
 bucket=_bucket()
 # Remove completion marker first, so a partially deleted model is not restored.
 for filename in reversed(FILES):
  try:bucket.blob(f'{PREFIX}/{model_id}/{filename}').delete()
  except NotFound:pass
