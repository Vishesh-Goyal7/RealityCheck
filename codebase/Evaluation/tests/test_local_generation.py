from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Phase_2/src'))
from model_clients.local_transformers_client import LocalTransformersClient


class LocalGenerationTests(unittest.TestCase):
    def test_mutable_revision_is_rejected_before_loading(self):
        with self.assertRaises(ValueError):
            LocalTransformersClient('fixture','main')

    def test_prompt_tokens_are_not_returned_as_completion_and_zero_pad_is_preserved(self):
        import torch
        class Inputs(dict):
            def to(self,device):return self
        class Tokenizer:
            chat_template='fixture';pad_token_id=0;eos_token_id=9
            def apply_chat_template(self,*args,**kwargs):
                return Inputs(input_ids=torch.tensor([[11,12,13]]))
            def decode(self,tokens,**kwargs):
                self.decoded=tokens.tolist()
                return 'Fixture completion.'
        class Model:
            dtype=torch.float32
            config=types.SimpleNamespace(max_position_embeddings=10)
            generation_config=types.SimpleNamespace(eos_token_id=[9])
            def to(self,device):return self
            def eval(self):return self
            def generate(self,**kwargs):
                self.kwargs=kwargs
                return torch.tensor([[11,12,13,7,8,9]])
        tokenizer,model=Tokenizer(),Model()
        fake=types.ModuleType('transformers')
        fake.AutoTokenizer=types.SimpleNamespace(from_pretrained=lambda *a,**k:tokenizer)
        fake.AutoModelForCausalLM=types.SimpleNamespace(from_pretrained=lambda *a,**k:model)
        with patch.dict(sys.modules,{'transformers':fake}):
            client=LocalTransformersClient('fixture','a'*40,max_new_tokens=3,temperature=0.)
        result=client.generate_answer('fixture','System','Question')
        self.assertEqual(tokenizer.decoded,[7,8,9])
        self.assertEqual(model.kwargs['pad_token_id'],0)
        self.assertEqual(result.raw_api_response['usage']['total_tokens'],6)
        self.assertEqual(result.raw_api_response['choices'][0]['finish_reason'],'stop')
        self.assertEqual(result.raw_api_response['seed'],42)
        client.max_new_tokens=8
        with self.assertRaises(ValueError):client.generate_answer('fixture','System','Question')
        with self.assertRaises(ValueError):client.generate_answer('another-model','System','Question')
