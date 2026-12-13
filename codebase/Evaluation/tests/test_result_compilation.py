import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from compile_revision_results import compile_results


class ResultCompilationTests(unittest.TestCase):
    def test_proxy_output_cannot_become_independent_accuracy(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'proxy.json';p.write_text(json.dumps({'summary':{'accuracy':.99}}))
            with self.assertRaises(ValueError):compile_results([p])
