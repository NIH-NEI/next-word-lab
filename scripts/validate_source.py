#!/usr/bin/env python3
"""Run source tests and JS syntax checks, optionally verify prepared runtime.

python3 scripts/validate_source.py
python3 scripts/validate_source.py --runtime
No model training, Docker execution or download occurs here. Source-only PASS
is not a model/runtime PASS. Node is optional; absence is reported as NOT RUN.
"""
import argparse,shutil,subprocess,sys
from prepare_runtime import ROOT,verify


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runtime',action='store_true');a=p.parse_args()
 subprocess.run([sys.executable,'-m','unittest','discover','-s',str(ROOT/'tests'),'-p','test_*.py','-v'],check=True)
 node=shutil.which('node')
 if node:subprocess.run([node,'--check',str(ROOT/'app/lab.js')],check=True);print('PASS: application JavaScript syntax.')
 else:print('NOT RUN: JavaScript syntax (install Node.js to include it).')
 if a.runtime:print('PASS: '+str(verify(ROOT/'runtime'))+' runtime files verified.')
 else:print('NOT RUN: runtime asset validation (request --runtime after preparation).')
 print('PASS: requested source checks. No Docker/model execution claimed.')
if __name__=='__main__':main()
