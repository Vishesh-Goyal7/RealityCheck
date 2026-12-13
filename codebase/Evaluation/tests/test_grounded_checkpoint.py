import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'Phase_5/src'))
sys.path.insert(0, str(ROOT/'Phase_6/src'))
from checkpoint import RequestCheckpoint, run_lock
from grounded_verifier import GroundedClaimVerifier
from phase5_runner import main, parse_args, validate_inputs
from answer_synthesizer import synthesize_record


def fixture():
    return {'id': 'q', 'model_name': 'fixture', 'question': 'Where is Paris?',
            'model_answer': 'Paris is in France.', 'evidence_results': [
                {'claim_id': f'c{i}', 'sentence_text': 'Paris is in France.',
                 'retrieval_status': 'ok', 'is_checkable': True, 'evidence_chunks': [
                     {'text': 'Paris is the capital of France and is located in northern France.',
                      'similarity_score': .8, 'chunk_id': 'p1',
                      'page_title': 'Paris', 'page_url': 'https://example.test/paris'}]}
                for i in range(3)]}


class FakeClient:
    def __init__(self, interrupt_on=None):
        self.calls = 0
        self.interrupt_on = interrupt_on

    def generate_answer(self, **kwargs):
        self.calls += 1
        if self.calls == self.interrupt_on:
            raise KeyboardInterrupt()
        return types.SimpleNamespace(raw_text='{"label":"supported","rationale":"Location is stated."}',
            raw_api_response={'choices': [{'finish_reason': 'stop'}],
                              'usage': {'prompt_tokens': 30, 'completion_tokens': 10}})


class GroundedCheckpointTests(unittest.TestCase):
    def test_interrupted_claim_is_not_resent_and_budget_persists(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'checkpoint.sqlite'
            cp = RequestCheckpoint(p, {'input': 'v1'})
            client = FakeClient(interrupt_on=2)
            verifier = GroundedClaimVerifier(client=client, model_id='fixture', max_calls=2, checkpoint=cp)
            with self.assertRaises(KeyboardInterrupt):
                verifier.verify_record(fixture())
            self.assertEqual(cp.attempts, 2)
            cp.close()
            cp = RequestCheckpoint(p, {'input': 'v1'}, resume=True)
            fresh = FakeClient()
            result = GroundedClaimVerifier(client=fresh, model_id='fixture', max_calls=2, checkpoint=cp).verify_record(fixture())
            labels = [r['verification_label'] for r in result['verification_results']]
            self.assertEqual(labels, ['supported', 'needs_manual_review', 'needs_manual_review'])
            self.assertEqual(fresh.calls, 0)
            self.assertIn('interrupted_request_not_retried', result['verification_results'][1]['decision_flags'])
            self.assertEqual(cp.summary()['request_states'], {'complete': 1, 'pending': 1})
            cp.close()

    def test_resume_rejects_changed_identity_and_wrong_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'checkpoint.sqlite'
            with self.assertRaises(ValueError):
                RequestCheckpoint(p, {}, resume=True)
            RequestCheckpoint(p, {'v': 1}).close()
            with self.assertRaises(ValueError):
                RequestCheckpoint(p, {'v': 1})
            with self.assertRaises(ValueError):
                RequestCheckpoint(p, {'v': 2}, resume=True)

    def test_exclusive_run_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            with run_lock(Path(tmp)/'run.lock'):
                with self.assertRaises(RuntimeError):
                    with run_lock(Path(tmp)/'run.lock'):
                        pass
            with run_lock(Path(tmp)/'run.lock'):
                pass

    def test_runner_resume_reuses_records_and_refuses_changed_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            input_path, output = root/'phase4.json', root/'out'
            input_path.write_text(json.dumps([fixture()]))
            args = ['--inputs', str(input_path), '--output-dir', str(output), '--backend', 'grounded', '--max-llm-calls', '2']
            client = FakeClient()
            def make(**kwargs):
                return GroundedClaimVerifier(client=client, model_id='fixture', **kwargs)
            with patch('grounded_verifier.GroundedClaimVerifier', side_effect=make), contextlib.redirect_stdout(io.StringIO()):
                main(args)
                self.assertEqual(client.calls, 2)
                first = (output/'phase4_with_verification.json').read_bytes()
                main([*args, '--resume'])
                self.assertEqual(client.calls, 2)
                self.assertEqual(first, (output/'phase4_with_verification.json').read_bytes())
                with self.assertRaises(FileExistsError):
                    main(args)
                input_path.write_text(json.dumps([dict(fixture(), question='Changed?')]))
                with self.assertRaises(ValueError):
                    main([*args, '--resume'])
            manifest = json.loads((output/'grounded_run_manifest.json').read_text())
            self.assertEqual(manifest['checkpoint']['reserved_request_attempts'], 2)
            self.assertEqual(len(manifest['sessions']), 2)

    def test_invalid_backend_options_and_duplicate_claims_fail_before_inference(self):
        with contextlib.redirect_stderr(io.StringIO()):
            for args in [['--backend','grounded','--disable-rules'],
                         ['--backend','nli','--resume'], ['--max-chunks','0']]:
                with self.assertRaises(SystemExit):
                    parse_args(['--inputs','unused', *args])
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'in.json'
            r = fixture()
            r['evidence_results'][1]['claim_id'] = 'c0'
            p.write_text(json.dumps([r]))
            args = parse_args(['--inputs', str(p), '--output-dir', str(Path(tmp)/'out')])
            with self.assertRaises(ValueError):
                validate_inputs(args, Path(args.output_dir))

    def test_synthesis_keeps_multisource_attribution_and_review_counts(self):
        sources = [{'page_url':'https://example.test/a','page_title':'A','chunk_id':'1'},
                   {'page_url':'https://example.test/b','page_title':'B','chunk_id':'2'}]
        rec = {'id':'q', 'verification_config': {'backend':'grounded_llm','model_id':'verifier'},
               'verification_results': [
                   {'claim_id':'a','sentence_text':'The original is wrong.', 'verification_label':'contradicted',
                    'best_contradicting_evidence': {'text':'Relevant passage.', 'sources':sources}},
                   {'claim_id':'b','sentence_text':'Unknown.', 'verification_label':'needs_manual_review'}]}
        result = synthesize_record(rec, enable_templates=False)
        self.assertEqual(result['claim_synthesis'][0]['evidence_sources'], sources)
        self.assertIsNone(result['claim_synthesis'][0]['evidence_url'])
        self.assertEqual(result['claim_synthesis'][0]['correction_validation'], 'not_a_repair')
        self.assertEqual(result['claim_synthesis'][0]['action'], 'withheld_for_review')
        self.assertEqual(result['verification_config']['model_id'], 'verifier')
        self.assertEqual(result['claim_counts']['needs_manual_review'], 1)
        self.assertEqual(sum(v for k,v in result['claim_counts'].items() if k != 'total'), 2)
        self.assertEqual(result['answer_status'], 'needs_manual_review')


if __name__ == '__main__':
    unittest.main()
