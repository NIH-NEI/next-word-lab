#!/usr/bin/env python3
"""Build a local Linux/AMD64 image after validating prepared runtime files.

Example: python3 scripts/build_image.py --tag next-word-lab:local
No push occurs. records current source/image identity in ignored reports/.
"""
from pathlib import Path
import argparse,json,subprocess
from prepare_runtime import verify
from release_common import ROOT,source_fingerprint


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tag',default='next-word-lab:local');p.add_argument('--version',default='source-unreleased');a=p.parse_args()
 verify(ROOT/'runtime');fingerprint=source_fingerprint()
 subprocess.run(['docker','build','--platform','linux/amd64','--build-arg','APP_VERSION='+a.version,'--tag',a.tag,str(ROOT)],check=True)
 if source_fingerprint()!=fingerprint:raise SystemExit('Image inputs changed during build; rebuild from stable source before testing/releasing.')
 image=json.loads(subprocess.check_output(['docker','image','inspect',a.tag],text=True))[0]
 report={'status':'PASS','scope':'Current local source build, not a Docker Hub publication.','tag':a.tag,'image_id':image['Id'],'source_fingerprint':fingerprint,'os':image['Os'],'architecture':image['Architecture'],'size_bytes':image['Size']}
 (ROOT/'reports').mkdir(exist_ok=True);(ROOT/'reports/build-image.json').write_text(json.dumps(report,indent=2)+'\n')
 frozen=subprocess.check_output(['docker','run','--rm','--platform','linux/amd64','--entrypoint','python',a.tag,'-m','pip','freeze'],text=True)
 (ROOT/'reports/requirements-linux-built.txt').write_text(frozen)
 print('PASS: local image built; no registry push performed.')
if __name__=='__main__':main()
