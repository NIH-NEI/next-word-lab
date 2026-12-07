#!/usr/bin/env python3
"""Publish a newly built/tested image only when explicitly requested.

Example (private Docker login must already be configured):
 python3 scripts/publish_image.py --image next-word-lab:local --tag tebuffer/next-word-lab:1.0.1 --publish

No upload occurs without --publish. The published 1.0.0 tag is kept unchanged.
A matching full container test is required before publishing a new image.
"""
import argparse,json,re,subprocess
from release_common import ROOT,current_pass,source_fingerprint


def command(*args):return subprocess.run(['docker',*args],capture_output=True,text=True)


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--image',required=True);p.add_argument('--tag',required=True);p.add_argument('--publish',action='store_true');a=p.parse_args()
 if not a.publish:p.error('No upload performed. Add --publish only when ready to release.')
 if not re.fullmatch(r'[a-z0-9._/-]+:[A-Za-z0-9_][A-Za-z0-9_.-]*',a.tag):p.error('Use an explicit repository:version tag.')
 if a.tag=='tebuffer/next-word-lab:1.0.0':p.error('The published 1.0.0 tag is frozen. Choose a new release version.')
 result=command('image','inspect',a.image)
 if result.returncode:p.exit(1,result.stderr)
 image=json.loads(result.stdout)[0];report=ROOT/'reports/container-smoke.json'
 if not report.exists() or not current_pass(json.loads(report.read_text()),image['Id'],source_fingerprint()):p.exit(1,'Run the current-source container test with --large for this exact local image before publishing.\n')
 previous=command('manifest','inspect',a.tag)
 if previous.returncode==0 and json.loads(previous.stdout).get('config',{}).get('digest')!=image['Id']:p.exit(1,'Remote version already identifies a different image. Choose a new version.\n')
 subprocess.run(['docker','tag',a.image,a.tag],check=True)
 log=ROOT/'reports/docker-hub-push.log'
 with log.open('w') as output:result=subprocess.run(['docker','push',a.tag],stdout=output,stderr=subprocess.STDOUT)
 if result.returncode:p.exit(1,'Push failed; see reports/docker-hub-push.log. Authenticate privately.\n')
 match=re.search(r'digest: (sha256:[0-9a-f]{64})',log.read_text())
 if not match:p.exit(1,'No registry digest returned; inspect the remote image before claiming publication.\n')
 reference=a.tag.rsplit(':',1)[0]+'@'+match.group(1);remote=command('manifest','inspect',reference)
 if remote.returncode or json.loads(remote.stdout).get('config',{}).get('digest')!=image['Id']:p.exit(1,'Remote digest/configuration verification failed.\n')
 receipt={'status':'PASS','tag':a.tag,'immutable_reference':reference,'image_id':image['Id'],'source_fingerprint':source_fingerprint()}
 (ROOT/'reports/docker-hub-push.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS: published and verified '+reference)
if __name__=='__main__':main()
