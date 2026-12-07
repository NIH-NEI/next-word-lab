"""Test the built image with bundled assets and a disposable test-only volume.

Starts a uniquely named container on an automatically chosen loopback port. Tests
real inference, fine-tuning, save/reload across restart and deletion of its own
test model. Existing workshop containers, models and volumes are untouched.
"""
from pathlib import Path
import argparse
import json
import platform
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

ROOT=Path(__file__).resolve().parents[1]


def docker(*args,check=True):
    result=subprocess.run(['docker',*args],capture_output=True,text=True)
    if check and result.returncode:raise RuntimeError('Docker command failed: '+result.stderr[-2000:])
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',default='next-word-lab:local')
    parser.add_argument('--large',action='store_true',help='Also verify the pinned base and test base/uveitis inference. Needed for publication.')
    parser.add_argument('--base-dir',type=Path,help='Optional already-cached upstream base, mounted read-only; avoids a new download.')
    parser.add_argument('--tmpfs-cache',action='store_true',help='Use a 256 MB memory-backed /tmp for ephemeral Torch caches; model data still persists in the test volume.')
    args=parser.parse_args();name='next-word-lab-test-'+uuid.uuid4().hex[:10];volume=name+'-data'
    checks=[];created=False;started=False;host=None
    tmpfs=['--tmpfs','/tmp:rw,nosuid,nodev,size=256m,mode=1777'] if args.tmpfs_cache else []
    base_mount=['--mount','type=bind,src='+str(args.base_dir.resolve())+',dst=/data/smollm2-360m-base,readonly'] if args.base_dir else []
    sys.path.insert(0,str(ROOT/'scripts'))
    from release_common import source_fingerprint
    fingerprint=source_fingerprint()
    build_path=ROOT/'reports/build-image.json'
    if not build_path.is_file():raise SystemExit('First build the current source with scripts/build_image.py.')
    build=json.loads(build_path.read_text());image_id=docker('image','inspect',args.image,'--format','{{.Id}}').stdout.strip()
    if build.get('image_id')!=image_id or build.get('source_fingerprint')!=fingerprint:
        raise SystemExit('Current source/image differs from the recorded build; rebuild with scripts/build_image.py.')
    def record(label):checks.append({'check':label,'status':'PASS'});print('PASS:',label,flush=True)
    def request(path,data=None):
        body=json.dumps(data).encode() if data is not None else None
        r=urllib.request.Request(host+path,data=body,headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(r,timeout=1200) as response:return json.load(response)
    def ready():
        deadline=time.monotonic()+240
        while time.monotonic()<deadline:
            try:
                if request('/healthz')['mode']=='shared-instructor-workspace':return
            except (urllib.error.URLError,TimeoutError,ConnectionError):
                status=docker('inspect','--format','{{.State.Running}}',name,check=False)
                if status.stdout.strip()!='true':raise RuntimeError(docker('logs',name,check=False).stdout[-2000:])
                time.sleep(.5)
        raise TimeoutError('Container health did not become ready.')
    try:
        inspect_code="import os,json;from pathlib import Path;p=Path('/opt/next-word');print(json.dumps({'uid':os.geteuid(),'tiny':(p/'app/model/model.pt').is_file(),'adapter':(p/'uveitis-adapter/adapter_model.safetensors').is_file(),'forbidden':[str(f) for f in p.rglob('*') if f.is_file() and (f.suffix=='.pdf' or f.name in ['model.safetensors','uveitis-corpus.txt','uveitis-example.txt'])]}))"
        contents=json.loads(docker('run','--rm','--platform','linux/amd64','--entrypoint','python',args.image,'-c',inspect_code).stdout)
        assert contents['uid']==10001 and contents['tiny'] and contents['adapter'] and not contents['forbidden']
        record('Non-root image bundles tiny/adapter assets, excludes upstream base and publication texts')
        docker('volume','create','--label','next-word-lab-purpose=disposable-release-test',volume);created=True
        docker('run','-d','--name',name,'--platform','linux/amd64','--init',
            '--publish','127.0.0.1::8080',
            '--volume',volume+':/data',*base_mount,*tmpfs,args.image);started=True
        endpoint=docker('port',name,'8080/tcp').stdout.strip();host='http://'+endpoint
        ready();record('Linux container health reaches the original shared workspace')
        smoke=subprocess.run([sys.executable,str(ROOT/'scripts/smoke_test.py'),host,*(['--large'] if args.large else [])],capture_output=True,text=True,timeout=1800)
        assert smoke.returncode==0,smoke.stdout+smoke.stderr
        record('Real tiny-model endpoints pass'+('; pinned download/base/uveitis endpoints also pass' if args.large else '; larger-model checks NOT requested'))
        assert len(request('/publications.json'))==14
        for path in ['/uveitis-corpus.txt','/uveitis-example.txt','/research-report.html']:
            try:request(path)
            except urllib.error.HTTPError as e:assert e.code==404
            else:raise AssertionError('Excluded publication text is accessible')
        record('Bibliography is available and full-text publication routes are excluded')
        passage='Ben has a blue box. The blue box holds a small red ball. Ben opens the blue box and finds the red ball. '
        job=request('/api/lab/fine-tune-start',{'name':'Disposable Docker release check','passage':passage*3})['job']
        deadline=time.monotonic()+480
        while time.monotonic()<deadline:
            status=request('/api/lab/fine-tune-status',{'job':job['id']})['job']
            if status['state']=='failed':raise AssertionError(status.get('error'))
            if status['state']=='saved':break
            time.sleep(.5)
        else:raise TimeoutError('Container test fine-tune did not complete.')
        model_id=status['model']['id']
        assert any(row['id']==model_id for row in request('/api/lab/saved-models'))
        prediction=request('/api/lab/saved-predict',{'model_id':model_id,'prompt':'Ben opens','temperature':0})
        assert prediction['chosen']['id']>=0
        record('Live tiny-model fine-tuning saves a usable model')
        docker('restart',name)
        host='http://'+docker('port',name,'8080/tcp').stdout.strip()
        ready()
        assert any(row['id']==model_id for row in request('/api/lab/saved-models'))
        repeated=request('/api/lab/saved-predict',{'model_id':model_id,'prompt':'Ben opens','temperature':0})
        assert prediction['chosen']==repeated['chosen']
        record('Saved model survives container restart and reloads consistently')
        request('/api/lab/delete-saved-model',{'model_id':model_id})
        assert not any(row['id']==model_id for row in request('/api/lab/saved-models'))
        record('Delete control removes only the disposable test model')
        if args.large:
            cached=docker('run','--rm','--platform','linux/amd64','--network','none','--env','HF_HUB_OFFLINE=1','--env','NEXT_WORD_ALLOW_MODEL_DOWNLOAD=0','--volume',volume+':/data',*base_mount,args.image,'--download-base')
            assert 'Offline use is ready' in cached.stdout
            record('Pinned base remains verified and available with networking disabled')
        report={'status':'PASS','image':args.image,'image_id':docker('image','inspect',args.image,'--format','{{.Id}}').stdout.strip(),'platform':'linux/amd64','host_architecture':platform.machine(),'docker_engine_architecture':docker('info','--format','{{.Architecture}}').stdout.strip(),'host_architecture_note':'Functional Linux/AMD64 test only; may use emulation on other engine architectures. Not an AWS capacity measurement.',
                'checks':checks,'original_endpoint_checks':smoke.stdout,'non_root_uid':contents['uid'],'tiny_and_adapter_embedded':True,'upstream_base_embedded':False,'upstream_base_downloaded_and_verified':args.large and not bool(args.base_dir),'upstream_base_verified':args.large,'large_model_tested':args.large,'temporary_cache':'256 MB tmpfs' if args.tmpfs_cache else 'container filesystem','base_source':'readonly supplied directory' if args.base_dir else 'fresh-volume first-use download','source_fingerprint':fingerprint,
                'existing_user_containers_or_volumes_modified':False}
        (ROOT/'reports').mkdir(exist_ok=True)
        (ROOT/'reports/container-smoke.json').write_text(json.dumps(report,indent=2)+'\n')
    except Exception:
        if started:
            print(docker('logs',name,check=False).stdout[-6000:],flush=True)
            print(docker('exec',name,'tail','-n','80','/tmp/next-word-smollm-worker.log',check=False).stdout[-6000:],flush=True)
        raise
    finally:
        if started:docker('rm','--force',name,check=False)
        if created:docker('volume','rm',volume,check=False)


if __name__=='__main__':main()
