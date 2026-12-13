"""Pinned local open-weight generation; no WatsonX configuration or credentials."""
from dataclasses import dataclass
import re
import time


@dataclass
class LocalGenerationResult:
    model_id: str
    raw_text: str
    raw_api_response: dict


class LocalTransformersClient:
    def __init__(self, model_id, revision, *, device='cpu', max_new_tokens=80,
                 temperature=.1, top_p=1., seed=42, local_files_only=False):
        if not re.fullmatch(r'[0-9a-f]{40}', revision):
            raise ValueError('An exact 40-character model commit is required')
        if max_new_tokens < 1 or temperature < 0 or not 0 < top_p <= 1:
            raise ValueError('Invalid local generation settings')
        if device not in {'cpu','mps','cuda'}:
            raise ValueError('Explicit cpu, mps or cuda device required')
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.model_id, self.revision = model_id, revision
        self.device, self.max_new_tokens = device, max_new_tokens
        self.temperature, self.top_p, self.seed = temperature, top_p, seed
        self.request_index = 0
        self.tokenizer = AutoTokenizer.from_pretrained(model_id,revision=revision,
            trust_remote_code=False,local_files_only=local_files_only)
        self.model = AutoModelForCausalLM.from_pretrained(model_id,revision=revision,
            trust_remote_code=False,use_safetensors=True,torch_dtype=torch.float32,
            local_files_only=local_files_only).to(device).eval()
        if not self.tokenizer.chat_template:
            raise ValueError('Model must provide a chat template; no silent prompt substitution')

    def generate_answer(self, model_id, system_prompt, user_prompt):
        if model_id != self.model_id:
            raise ValueError('Requested model differs from loaded local model')
        import torch
        seed = self.seed+self.request_index
        self.request_index += 1
        torch.manual_seed(seed)
        messages = [{'role':'system','content':system_prompt},{'role':'user','content':user_prompt}]
        inputs = self.tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,
            return_dict=True,return_tensors='pt').to(self.device)
        input_tokens = inputs['input_ids'].shape[-1]
        window = self.model.config.max_position_embeddings
        if input_tokens+self.max_new_tokens > window:
            raise ValueError('Prompt plus output exceeds model context; no silent truncation')
        generation = {'max_new_tokens':self.max_new_tokens,'do_sample':self.temperature > 0,
                      'pad_token_id':self.tokenizer.pad_token_id if self.tokenizer.pad_token_id is not None else self.tokenizer.eos_token_id}
        if self.temperature > 0:
            generation.update(temperature=self.temperature,top_p=self.top_p)
        start = time.perf_counter()
        with torch.inference_mode():
            output = self.model.generate(**inputs,**generation)
        completion = output[0,input_tokens:]
        raw = self.tokenizer.decode(completion,skip_special_tokens=True).strip()
        if not raw:
            raise ValueError('Empty local model response')
        eos = self.model.generation_config.eos_token_id
        eos = eos if isinstance(eos,list) else [eos]
        finished = bool(len(completion) and int(completion[-1]) in eos)
        return LocalGenerationResult(model_id,raw,{
            'backend':'local_transformers','model_id':model_id,'revision':self.revision,
            'device':self.device,'dtype':str(self.model.dtype),'seed':seed,
            'choices':[{'finish_reason':'stop' if finished else 'length'}],
            'usage':{'prompt_tokens':input_tokens,'completion_tokens':len(completion),
                     'total_tokens':input_tokens+len(completion)},
            'generation':generation,'latency_seconds':time.perf_counter()-start})
