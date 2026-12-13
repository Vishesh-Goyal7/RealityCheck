import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from prepare_halueval_correction_track import prepare
from provenance import file_identity


class ReviewAndTransferTests(unittest.TestCase):
    def test_transfer_inputs_exclude_supplied_context_and_published_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'halueval.jsonl'
            source.write_text('\n'.join(json.dumps({'question':q,'right_answer':'Fixture right',
                'hallucinated_answer':'Fixture wrong','knowledge':'Private fixture context'})
                for q in ['Development question?','Reserved question?'])+'\n')
            split=root/'split.json';split.write_text(json.dumps({'benchmark':'halueval','input':file_identity(source),
                'development_ids':[0],'heldout_ids':[1]}))
            out=prepare(source,split,root/'prepared',sample_size=1)
            records=json.loads((out/'benchmark_answers.json').read_text())
            self.assertEqual(len(records),2)
            self.assertTrue(all(r['question']=='Development question?' for r in records))
            self.assertTrue(all(r['model_id'] is None for r in records))
            for r in records:
                self.assertNotIn('knowledge',r)
                self.assertNotIn('gold_label',r)
                self.assertNotIn('published_label',r)
            self.assertNotIn('Private fixture context',(out/'benchmark_answers.json').read_text())
