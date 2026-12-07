"""Packaging-boundary tests; does not claim Docker or model execution."""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import os
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('entrypoint',ROOT/'entrypoint.py')
entry=importlib.util.module_from_spec(spec);spec.loader.exec_module(entry)


class ReleaseTests(unittest.TestCase):
    def test_original_model_math_unchanged(self):
        records={r['destination']:r for r in json.loads((ROOT/'tests/fixtures/source-baseline.json').read_text())['files']}
        for name in ['our_model.py','smollm_bridge.py','cloud_storage.py']:
            digest=hashlib.sha256((ROOT/'app'/name).read_bytes()).hexdigest()
            self.assertEqual(digest,records['app/'+name]['original_sha256'])

    def test_explicit_app_source_allowlist(self):
        names={p.name for p in (ROOT/'app').iterdir() if p.is_file()}
        self.assertEqual(names,{'index.html','lab.js','lab.css','server.py','our_model.py','smollm_bridge.py','smollm_worker.py','cloud_storage.py','publications.json','base_assets.py','base-model-manifest.json'})

    def test_worker_math_unchanged_except_base_preload(self):
        records={r['destination']:r for r in json.loads((ROOT/'tests/fixtures/source-baseline.json').read_text())['files']}
        worker=(ROOT/'app/smollm_worker.py').read_text().replace('from base_assets import ensure_base\n','').replace('  ensure_base(BASE)\n','')
        self.assertEqual(hashlib.sha256(worker.encode()).hexdigest(),records['app/smollm_worker.py']['original_sha256'])

    def test_runtime_manifest_scope(self):
        data=json.loads((ROOT/'data/runtime-assets.json').read_text())
        self.assertEqual(len(data['files']),28)
        for row in data['files']:
            self.assertNotIn(Path(row['path']).suffix,['.pdf'])
            self.assertNotIn(Path(row['path']).name,['model.safetensors','uveitis-corpus.txt','uveitis-example.txt'])
        self.assertIn('@sha256:',data['source_image'])

    def test_cached_base_integrity_and_offline_errors(self):
        spec=importlib.util.spec_from_file_location('base_assets',ROOT/'app/base_assets.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);manifest=root/'manifest.json';base=root/'base';base.mkdir()
            data=b'example pinned asset';(base/'config.json').write_bytes(data)
            manifest.write_text(json.dumps({'files':[{'name':'config.json','bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}]}))
            with patch.object(module,'MANIFEST',manifest), patch.dict(os.environ,NEXT_WORD_ALLOW_MODEL_DOWNLOAD='0'):
                self.assertEqual(module.ensure_base(base),base)
                (base/'config.json').write_bytes(b'X'*len(data))
                with self.assertRaisesRegex(ValueError,'verification failed'):module.ensure_base(base)
                (base/'config.json').unlink()
                with self.assertRaisesRegex(ValueError,'cached SmolLM2 base is missing'):module.ensure_base(base)

    def test_bibliography_only(self):
        rows=json.loads((ROOT/'app/publications.json').read_text())
        self.assertEqual(len(rows),14)
        self.assertTrue(all(r['title'] and r['year'] for r in rows))
        self.assertTrue(all(not r['doi'] or r['url'].startswith('https://doi.org/') for r in rows))
        self.assertFalse(any('text' in r or 'pdf' in r for r in rows))

    def test_no_full_text_ui_links(self):
        for name in ['index.html','lab.js']:
            text=(ROOT/'app'/name).read_text()
            for term in ['uveitis-corpus.txt','uveitis-example.txt','8878/']:
                self.assertTrue(term not in text,'Excluded text link remains: '+term)

    def test_shared_workspace_not_multiuser(self):
        text=(ROOT/'app/server.py').read_text()
        self.assertIn('shared-instructor-workspace',text)
        self.assertNotIn('session_runtime',text)
        self.assertNotIn('smollm_pool',text)

    def test_docker_boundary(self):
        text=(ROOT/'Dockerfile').read_text()
        self.assertNotIn('COPY assets',text)
        self.assertNotIn('COPY . .',text)
        self.assertIn('USER lab',text)
        self.assertIn('COPY app/index.html',text)
        self.assertTrue((ROOT/'.dockerignore').read_text().splitlines()[1]=='**')

    def test_missing_and_complete_asset_check(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);app=root/'app';tiny=app/'model';base=root/'base';adapter=root/'adapter'
            with patch.dict(os.environ,SMOLLM_BASE_DIR=str(base),SMOLLM_ADAPTER_DIR=str(adapter)):
                self.assertGreater(len(entry.missing_assets(app)),20)
                for path in entry.missing_assets(app):
                    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);p.touch()
                self.assertEqual(entry.missing_assets(app),[])

    def test_python_syntax(self):
        for p in [*ROOT.glob('*.py'),*(ROOT/'app').glob('*.py'),*(ROOT/'scripts').glob('*.py')]:
            ast.parse(p.read_text(),filename=str(p))


if __name__=='__main__':unittest.main(verbosity=2)
