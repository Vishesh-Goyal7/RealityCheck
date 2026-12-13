import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from fever_snapshot import build_index,FeverSnapshotRetriever
from score_fever_evidence import score


class FeverEvidenceTests(unittest.TestCase):
    def test_external_runner_snapshot_path_never_uses_live_retrieval(self):
        from run_external_benchmark import run
        from provenance import file_identity
        class Embedder:
            metadata={'fixture':True}
            def rank(self,query,texts,top_k):return [(i,.9) for i,_ in enumerate(texts[:top_k])]
        class Verifier:
            def __init__(self,**kwargs):self.nli=types.SimpleNamespace(metadata={'fixture':True})
            def verify_claim(self,evidence):
                return {'verification_label':'supported','temporal_decision':{},'chunk_verifications':[
                    {'chunk_id':c['chunk_id'],'text':c['text'],'entailment_score':.99,
                     'contradiction_score':.001,'neutral_score':.009,'core_overlap':1.,
                     'phase5_usable_score':.9} for c in evidence['evidence_chunks']]}
        class Retriever:
            def __init__(self,**kwargs):pass
            def retrieve_for_claim(self,*args,**kwargs):raise AssertionError('Live retrieval must not run')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);wiki=root/'wiki';wiki.mkdir()
            (wiki/'wiki.jsonl').write_text(json.dumps({'id':'Paris','lines':'0\tParis is in France.'})+'\n')
            db=root/'index.sqlite';corpus=build_index(wiki,db)
            source=root/'dev.jsonl';source.write_text(json.dumps({'id':1,'claim':'Paris is in France.',
                'label':'SUPPORTS','evidence':[[[1,1,'Paris',0]]]})+'\n')
            split=root/'split.json';split.write_text(json.dumps({'benchmark':'fever','input':file_identity(source),
                'development_ids':['1'],'heldout_ids':[]}))
            args=types.SimpleNamespace(benchmark='fever',input=str(source),sample_size=1,seed=42,
                reference_date='2026-11-23',output_dir=str(root/'run'),split_manifest=str(split),
                partition='development',exclude_results=None,nli_model='fixture',nli_revision=None,
                nli_device='cpu',fever_snapshot_db=str(db),fever_corpus_manifest=str(corpus),fever_candidate_sentences=5)
            modules={}
            for name,field,value in [('embedder','EvidenceEmbedder',Embedder),('claim_verifier','ClaimVerifier',Verifier),
                                     ('retriever','EvidenceRetriever',Retriever),('wiki_client','SourceAwareClient',lambda **k:None)]:
                module=types.ModuleType(name);setattr(module,field,value);modules[name]=module
            with patch.dict(sys.modules,modules):run(args)
            report=json.loads((root/'run/summary.json').read_text())
            self.assertEqual(report['fever_primary_scores']['full']['strict_fever_score']['rate'],1.)
            predictions=json.loads((root/'run/full_fever_predictions.json').read_text())
            self.assertEqual(predictions[0]['predicted_evidence'],[['Paris',0]])

    def test_original_line_ids_survive_indexing_and_no_live_url_is_invented(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);wiki=root/'wiki';wiki.mkdir()
            (wiki/'wiki-001.jsonl').write_text(json.dumps({'id':'Paris','lines':
                '0\tParis is in France.\tFrance\n7\tParis is a capital city.\tCity'})+'\n')
            p=root/'index.sqlite';manifest=build_index(wiki,p)
            retriever=FeverSnapshotRetriever(p,manifest)
            found=retriever.retrieve('Paris France')
            self.assertEqual({r['fever_line'] for r in found},{0,7})
            self.assertTrue(all(r['page_url'] is None for r in found))
            retriever.close()
            with p.open('ab') as f:f.write(b'tampered')
            with self.assertRaises(ValueError):FeverSnapshotRetriever(p,manifest)

    def test_partial_evidence_and_sixth_sentence_do_not_pass_strict_scoring(self):
        gold=[{'id':'q','claim':'Fixture claim','label':'SUPPORTS','evidence':[
            [[1,1,'Page',1],[1,2,'Page',2]],[[2,1,'Alternative',7]]]},
            {'id':'nei','claim':'Unknown fixture','label':'NOT ENOUGH INFO','evidence':[]}]
        predictions=[{'id':'q','predicted_label':'SUPPORTS','predicted_evidence':[
            ['Page',1],['Other',2],['Other',3],['Other',4],['Other',5],['Page',2]]},
            {'id':'nei','predicted_label':'NOT ENOUGH INFO','predicted_evidence':[]}]
        result=score(predictions,gold,['q','nei'],resamples=100)
        self.assertEqual(result['strict_fever_score']['rate'],.5)
        self.assertEqual(result['label_accuracy']['rate'],1.)
        predictions[0]['predicted_evidence']=[['Alternative',7]]
        self.assertEqual(score(predictions,gold,['q','nei'],resamples=100)['strict_fever_score']['rate'],1.)
        with self.assertRaises(ValueError):score(predictions[:1],gold,['q','nei'],resamples=100)
