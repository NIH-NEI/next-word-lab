"""Check bundled assets; start the workshop app or preload the upstream base."""
from pathlib import Path
import os
import sys

APP = Path(__file__).resolve().parent / 'app'
TINY_FILES = [
    'tokenizer.json', 'example_story.txt', 'training_report.json', 'model.pt',
    'batch_stretches.json', 'batch_example.json', 'teaching_examples.json',
    'detective-corpus.json', 'model-empty.bin', 'model-inspection.json',
    'model-contents.png', 'uveitis-model-info.json',
    *[f'checkpoint-{n}.pt' for n in [0,100,500,1000,2000,3000,10000]],
    *[f'dataset-{n}.txt' for n in ['all','train','validation','test']],
]


def missing_assets(app=APP):
    paths = [app / 'model' / name for name in TINY_FILES]
    adapter = Path(os.environ.get('SMOLLM_ADAPTER_DIR',str(APP.parent/'uveitis-adapter')))
    paths += [adapter / n for n in ['adapter_config.json','adapter_model.safetensors']]
    return [str(p) for p in paths if not p.is_file() or not os.access(p,os.R_OK)]


def main():
    missing = missing_assets()
    if missing:
        print('The Next Word Lab bundled runtime is incomplete or unreadable. Re-pull the release image.',file=sys.stderr)
        print('Missing or unreadable files:\n  '+'\n  '.join(missing),file=sys.stderr)
        return 2
    if len(sys.argv)>1 and sys.argv[1]=='--download-base':
        sys.path.insert(0,str(APP))
        from base_assets import ensure_base
        ensure_base(os.environ.get('SMOLLM_BASE_DIR','/data/smollm2-360m-base'))
        print('Pinned SmolLM2 base is cached and verified. Offline use is ready.')
        return 0
    os.execv(sys.executable,[sys.executable,'-B',str(APP/'server.py')])


if __name__=='__main__':
    raise SystemExit(main())
