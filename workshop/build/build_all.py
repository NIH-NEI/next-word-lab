"""Rebuild the portable revised teaching kit without author-project dependencies.

python3 workshop/build/build_all.py [--output-dir /path/to/empty/output]
Requires requirements-build.txt, Node.js on PATH and a normal Python 3.11+.
No model training, network calls or source-article/participant-data access.
"""
from pathlib import Path
import argparse,os,subprocess,sys
ROOT=Path(__file__).resolve().parent
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--output-dir',type=Path,default=ROOT.parent/'instructor-guide')
 args=parser.parse_args();destination=args.output_dir.expanduser().resolve()
 if destination==ROOT or ROOT in destination.parents:parser.error('Choose an output directory outside the build source tree.')
 env=os.environ.copy();env['WORKSHOP_SOURCE_DIR']=str(ROOT);env['WORKSHOP_OUTPUT_DIR']=str(destination)
 for script in ['01_build_guide.py','02_build_cards.py','03_build_handouts.py','04_build_companions.py','05_build_portal.py','06_validate_and_package.py']:
  subprocess.run([sys.executable,str(ROOT/'scripts'/script)],check=True,cwd=ROOT,env=env)
