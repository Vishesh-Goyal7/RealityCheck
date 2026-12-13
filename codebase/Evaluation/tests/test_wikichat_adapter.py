import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from run_wikichat_baseline import UPSTREAM_COMMIT, invoke_worker, validate_public_args, verify_checkout


class WikiChatAdapterTests(unittest.TestCase):
    def test_public_config_cannot_silently_disable_author_stages(self):
        good={'engine':'local','colbert_endpoint':'http://127.0.0.1:5000/search'}
        self.assertEqual(validate_public_args(good),good)
        for extra in [{'skip_verification':True},{'pipeline':'retrieve_and_generate'},{'api_key':'not-a-key'}]:
            with self.assertRaises(ValueError):validate_public_args(dict(good,**extra))
        with self.assertRaises(ValueError):
            validate_public_args(dict(good,colbert_endpoint='https://name:password@example.test'))

    def test_checkout_commit_and_source_edits_are_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in ['pipelines/chatbot.py','pipelines/pipeline_arguments.py','llm_config.yaml']:
                p=root/name;p.parent.mkdir(exist_ok=True);p.write_text('# fixture\n')
            with patch('run_wikichat_baseline.subprocess.run',side_effect=[
                subprocess.CompletedProcess([],0,UPSTREAM_COMMIT+'\n',''),
                subprocess.CompletedProcess([],0,'pipelines/chatbot.py\n','')]):
                with self.assertRaises(ValueError):verify_checkout(root)

    def test_worker_preserves_official_api_contract_and_fresh_history(self):
        # Contract fixture only; does not claim a real WikiChat benchmark run.
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for package in ['pipelines','llm']:
                (root/package).mkdir();(root/package/'__init__.py').write_text('')
            (root/'pipelines/chatbot.py').write_text('''
class Turn:
    agent_utterance = 'fixture answer'
    def log(self): return {'fixture': True}
class Chatbot:
    def __init__(self,args):
        assert args.pipeline == 'early_combine' and args.do_refine
    def generate_next_turn(self,history,question,pipeline):
        assert history == [] and pipeline == 'early_combine' and question == 'Question?'
        return Turn()
''')
            (root/'pipelines/pipeline_arguments.py').write_text('''
def add_pipeline_arguments(p):
    p.add_argument('--pipeline');p.add_argument('--do_refine',action='store_true')
    p.add_argument('--engine');p.add_argument('--colbert_endpoint')
def check_pipeline_arguments(args): pass
''')
            (root/'llm/global_variables.py').write_text('prompt_logs=[]\ndef set_debug_mode(): pass\n')
            result=invoke_worker(sys.executable,root,'Question?',
                {'engine':'local','colbert_endpoint':'http://127.0.0.1:5000/search'},timeout=10)
            self.assertEqual(result['answer'],'fixture answer')
            self.assertTrue(result['refinement'])
            self.assertTrue(result['turn']['fixture'])
