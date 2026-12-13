import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from compare_model_runs import compare_runs


class ModelComparisonTests(unittest.TestCase):
    def test_capacity_comparison_rejects_different_evidence_or_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            dirs=[Path(tmp)/'a',Path(tmp)/'b']
            manifest={'input':{'sha256':'same'},'split_manifest':{'sha256':'same'},
                      'partition':'development','reference_date':'2026-11-23','candidate':{},
                      'implementation':[{'path':'verifier.py','sha256':'same'}],'nli':{'device':'cpu'}}
            rows=[{'id':'1','question':'Q','claim':'A','gold_label':'supported','pair_id':'1',
                   'qa_contextualization':{},'evidence':{'evidence_chunks':[{'text':'Evidence'}]},
                   'predictions':{'nli_gated':'supported'}}]
            for d in dirs:
                d.mkdir()
                (d/'manifest.json').write_text(json.dumps(manifest))
                (d/'detailed_results.json').write_text(json.dumps(rows))
            self.assertTrue(compare_runs(*dirs,['nli_gated'])['matched_examples_evidence_hypotheses_and_inference_code'])
            altered=copy.deepcopy(rows)
            altered[0]['evidence']['evidence_chunks'][0]['text']='Different evidence'
            (dirs[1]/'detailed_results.json').write_text(json.dumps(altered))
            with self.assertRaises(ValueError):compare_runs(*dirs,['nli_gated'])
            (dirs[1]/'detailed_results.json').write_text(json.dumps(rows))
            manifest['implementation'][0]['sha256']='changed'
            (dirs[1]/'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):compare_runs(*dirs,['nli_gated'])
