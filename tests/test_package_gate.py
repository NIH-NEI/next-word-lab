"""Publication gate tests use only temporary Git repositories and fake assets."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from package_source import collect_files


def git(root,*args):subprocess.run(['git','-C',str(root),*args],capture_output=True,check=True)


class PackageGateTests(unittest.TestCase):
 def test_ignored_and_untracked_private_files_never_selected(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory).resolve();git(root,'init','--quiet')
   (root/'.gitignore').write_text('private/\n*.secret\n')
   (root/'public.txt').write_text('Public source')
   (root/'private').mkdir();(root/'private/source-paper.pdf').write_text('private fixture')
   (root/'credentials.secret').write_text('fake secret fixture')
   (root/'untracked-notes.txt').write_text('unreviewed fixture')
   git(root,'add','--','.gitignore','public.txt')
   self.assertEqual([p.relative_to(root).as_posix() for p in collect_files(root)],['.gitignore','public.txt'])
   (root/'public.txt').write_text('unreviewed changed bytes')
   with self.assertRaisesRegex(ValueError,'unstaged changes'):collect_files(root)
 def test_empty_index_fails_instead_of_scanning_local_draft(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory).resolve();git(root,'init','--quiet');(root/'untracked.txt').write_text('not reviewed')
   with self.assertRaisesRegex(ValueError,'No tracked files'):collect_files(root)
 def test_runtime_requires_explicit_request_and_matching_hash(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory).resolve();git(root,'init','--quiet');(root/'data').mkdir();(root/'runtime/tiny').mkdir(parents=True)
   data=b'fake verified runtime';asset=root/'runtime/tiny/example.txt';asset.write_bytes(data)
   (root/'.gitignore').write_text('runtime/tiny/\n')
   manifest={'container_paths':{'tiny':'/example'},'files':[{'path':'tiny/example.txt','bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}]}
   (root/'data/runtime-assets.json').write_text(json.dumps(manifest))
   git(root,'add','--','.gitignore','data/runtime-assets.json')
   self.assertNotIn(asset,collect_files(root))
   self.assertIn(asset,collect_files(root,True))
   asset.write_bytes(b'corrupt')
   with self.assertRaisesRegex(ValueError,'mismatch'):collect_files(root,True)

if __name__=='__main__':unittest.main(verbosity=2)
