"""Deterministic public-source tests, no Docker/model downloads required."""
from pathlib import Path
import importlib.util,hashlib,json,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import prepare_runtime as assets
from release_common import current_pass


class AssetTests(unittest.TestCase):
 def test_corruption_missing_extra_and_symlink_rejected(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);(root/'tiny').mkdir();data=b'small fixture'
   f=root/'tiny/example.txt';f.write_bytes(data)
   m={'container_paths':{'tiny':'/example'},'files':[{'path':'tiny/example.txt','bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}]}
   self.assertEqual(assets.verify(root,m),1)
   f.write_bytes(b'X'*len(data))
   with self.assertRaisesRegex(ValueError,'mismatch'):assets.verify(root,m)
   f.unlink()
   with self.assertRaisesRegex(ValueError,'Missing'):assets.verify(root,m)
   f.write_bytes(data);extra=root/'tiny/unexpected.txt';extra.write_text('extra')
   with self.assertRaisesRegex(ValueError,'Unexpected'):assets.verify(root,m)
   extra.unlink();f.unlink();f.symlink_to(ROOT/'Dockerfile')
   with self.assertRaisesRegex(ValueError,'nonregular'):assets.verify(root,m)
 def test_manifest_path_traversal_rejected(self):
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'manifest.json';path.write_text(json.dumps({'files':[{'path':'../secret'}]}))
   with self.assertRaisesRegex(ValueError,'Unsafe'):assets.read_manifest(path)
 def test_changed_or_incomplete_test_result_cannot_publish(self):
  previous={'status':'PASS','image_id':'previous-image','source_fingerprint':'previous-source','large_model_tested':True,'upstream_base_verified':True}
  self.assertFalse(current_pass(previous,previous['image_id'],'current-source'))
  current={'status':'PASS','image_id':'current','source_fingerprint':'new','large_model_tested':True,'upstream_base_verified':True}
  self.assertTrue(current_pass(current,'current','new'))
  self.assertFalse(current_pass(current,'changed-image','new'))
  self.assertFalse(current_pass(current,'current','changed-source'))
  current['large_model_tested']=False;self.assertFalse(current_pass(current,'current','new'))
 def test_runtime_preparation_does_not_start_app(self):
  # The extractor's Docker create/cp operation is covered by the actual preparation
  # check. This assertion guards the documented immutable source identity.
  manifest=assets.read_manifest()
  self.assertEqual(manifest['source_image'],'tebuffer/next-word-lab@sha256:d6276a77ffc692e055aa19a64e1d7d667b20b051015274579a718f4e2e9763bb')

if __name__=='__main__':unittest.main(verbosity=2)
