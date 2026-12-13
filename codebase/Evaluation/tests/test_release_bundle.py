import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from build_reproducibility_bundle import build


class ReleaseBundleTests(unittest.TestCase):
    def test_archive_has_verified_sources_but_not_credentials_or_private_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            code=root/'codebase/Phase_5/src';code.mkdir(parents=True)
            (code/'verify.py').write_text('print("fixture")\n')
            (code/'.env').write_text('FIXTURE_SECRET=do-not-bundle')
            results=root/'results';results.mkdir()
            (results/'summary.json').write_text('{"fixture":true}')
            (results/'annotation_key_PRIVATE.json').write_text('{"private":true}')
            (results/'request.sqlite').write_bytes(b'fixture database')
            out=root/'bundle.zip';build(out,[results],project=root)
            with zipfile.ZipFile(out) as z:
                names=z.namelist()
                self.assertIn('codebase/Phase_5/src/verify.py',names)
                self.assertIn('results/summary.json',names)
                self.assertFalse(any('.env' in p or 'PRIVATE' in p or '.sqlite' in p for p in names))
                manifest=json.loads(z.read('bundle_manifest.json'))
                self.assertEqual(manifest['status'],'local_staging_not_published')
