import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from prepare_revision_splits import repair_text_duplicates,cross_partition_duplicates


class SplitTests(unittest.TestCase):
    def test_identical_claims_do_not_cross_partitions(self):
        rows=[{'id':1,'claim':'Paris is in France.'},{'id':2,'claim':' Paris  is in France. '},
              {'id':3,'claim':'Berlin is in Germany.'}]
        split={'development_ids':['1'],'heldout_ids':['2','3']}
        self.assertEqual(cross_partition_duplicates(rows,'fever',split),1)
        fixed=repair_text_duplicates(rows,'fever',split)
        self.assertEqual(fixed['heldout_ids'],['3'])
        self.assertEqual(fixed['moved_to_development_ids'],['2'])
        self.assertEqual(cross_partition_duplicates(rows,'fever',fixed),0)
