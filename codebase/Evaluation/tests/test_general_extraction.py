from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Phase_3/src'))
from claim_extractor import extract_claims_from_record,is_checkable


class GeneralExtractionTests(unittest.TestCase):
    def test_generic_policy_has_no_benchmark_keyword_shortcut(self):
        self.assertTrue(is_checkable('ireland and malta plus ireland',policy='legacy'))
        self.assertFalse(is_checkable('ireland and malta plus ireland',policy='generic'))
        self.assertTrue(is_checkable('Asterion was established in 1925.',policy='generic'))

    def test_generation_and_sampling_provenance_survive_extraction(self):
        result=extract_claims_from_record({'id':'q','question':'Where?','model_name':'local',
            'model_id':'pinned','category':'fixture','source_dataset':'fixture',
            'cleaned_response':'Paris is in France.','raw_response':'Paris is in France.',
            'raw_api_response':{'revision':'a'*40,'usage':{'total_tokens':10},'seed':42}},
            checkability_policy='generic')
        self.assertEqual(result['category'],'fixture')
        self.assertEqual(result['generation_provenance']['model_revision'],'a'*40)
        self.assertEqual(result['generation_provenance']['generation_usage']['total_tokens'],10)
        self.assertEqual(result['extraction_config']['unit'],'sentence_not_atomic_fact')
