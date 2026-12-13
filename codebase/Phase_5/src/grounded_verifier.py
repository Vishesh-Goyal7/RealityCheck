"""Opt-in hosted verification with explicit budget and uncalibrated confidence.

This backend makes additional LLM calls. It does not silently replace NLI and
does not claim a calibrated probability from the generative model's label.
"""
from collections import Counter
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import sys
import time

from evidence_filter import filter_evidence_chunks
from grounded_policy import SYSTEM,parse_verdict
from checkpoint import fingerprint


class GroundedClaimVerifier:
    def __init__(self, model_name='llama', max_calls=100, client=None, model_id=None,
                 max_chunks=5, min_evidence_score=.52, checkpoint=None, reference_date=None):
        if model_name not in {'llama','mistral'} or max_calls<0:
            raise ValueError('Invalid grounded verifier model or call budget')
        if client is None:
            phase2=Path(__file__).resolve().parents[2]/'Phase_2/src'
            sys.path.insert(0,str(phase2))
            from config import load_generation_config
            from model_clients.watsonx_client import WatsonxChatClient
            cfg=replace(load_generation_config(),temperature=0.,max_completion_tokens=160)
            model_id={'llama':cfg.llama_model_id,'mistral':cfg.mistral_model_id}[model_name]
            client=WatsonxChatClient(cfg)
        if not model_id:
            raise ValueError('Model identity required')
        if reference_date:
            from datetime import date
            date.fromisoformat(reference_date)
        self.reference_date=reference_date
        self.client,self.model_id=client,model_id
        cfg = getattr(client, 'cfg', None)
        self.client_config = ({k: getattr(cfg, k) for k in
            ['watsonx_url','timeout_seconds','max_completion_tokens','temperature','top_p',
             'time_limit_ms','use_chat_api','chat_api_version','text_api_version']} if cfg else
            {'implementation': type(client).__name__})
        self.checkpoint = checkpoint
        self.max_calls,self.calls_made=max_calls,checkpoint.attempts if checkpoint else 0
        self.max_chunks,self.min_evidence_score=max_chunks,min_evidence_score

    def verify_claim(self,evidence, *, request_context=None):
        chunks=filter_evidence_chunks(evidence.get('evidence_chunks',[]),max_chunks=self.max_chunks,
                                      min_adjusted_similarity=self.min_evidence_score)
        base={'claim_id':evidence.get('claim_id'),'sentence_text':evidence.get('sentence_text',''),
              'is_checkable':evidence.get('is_checkable',True),'verification_label':'insufficient_evidence',
              'support_score':None,'contradiction_score':None,'neutral_score':None,
              'confidence_kind':'generative_label_without_calibrated_probability',
              'evidence_strength':'none','usable_evidence_chunks':chunks,'chunk_verifications':[],
              'best_supporting_evidence':None,'best_contradicting_evidence':None,
              'decision_flags':['grounded_llm_backend'],'needs_manual_review':False,'verdict_reason':''}
        if not base['is_checkable'] or evidence.get('retrieval_status')=='skipped_non_checkable':
            base['is_checkable']=False
            base.update(verification_label='skipped_non_checkable',verdict_reason='Non-checkable claim preserved without a verifier call.')
            return base
        if not chunks:
            base['verdict_reason']='No usable retrieved evidence; no verifier call made.'
            return base
        payload={'question':evidence.get('question',''),'proposed_answer':base['sentence_text'],
                 'evidence':[c['text'] for c in chunks]}
        if evidence.get('reference_date'):
            from datetime import date
            date.fromisoformat(evidence['reference_date'])
            payload['reference_date']=evidence['reference_date']
        request_key = fingerprint({'context': request_context, 'claim': evidence,
                                   'model_id': self.model_id, 'system': SYSTEM,
                                   'payload': payload})
        if self.checkpoint:
            if request_context is None:
                raise ValueError('Checkpointed requests require a stable record/claim context')
            previous = self.checkpoint.lookup(request_key)
            if previous:
                if previous['state'] == 'complete':
                    return deepcopy(previous['result'])
                base.update(verification_label='needs_manual_review', needs_manual_review=True,
                            verdict_reason='Previous request interrupted; provider completion unknown. No automatic retry.',
                            decision_flags=['grounded_llm_backend', 'interrupted_request_not_retried'],
                            verifier_request_key=request_key, verifier_payload=payload)
                return base
        if self.calls_made>=self.max_calls:
            base.update(verification_label='needs_manual_review',needs_manual_review=True,
                        verdict_reason='Grounded verifier call budget exhausted.',decision_flags=['grounded_llm_backend','call_budget_exhausted'])
            return base
        base['verifier_payload']=payload
        base['verifier_request_key']=request_key
        if self.checkpoint and not self.checkpoint.reserve(request_key, self.max_calls):
            base.update(verification_label='needs_manual_review',needs_manual_review=True,
                        verdict_reason='Grounded verifier call budget exhausted.',
                        decision_flags=['grounded_llm_backend','call_budget_exhausted'])
            return base
        self.calls_made+=1
        start=time.perf_counter()
        try:
            response=self.client.generate_answer(model_id=self.model_id,system_prompt=SYSTEM,user_prompt=json.dumps(payload,ensure_ascii=False))
            base['raw_verifier_response']=response.raw_text
            base['raw_api_response']=response.raw_api_response
            finish=response.raw_api_response.get('choices',[{}])[0].get('finish_reason')
            if finish in {'length','max_tokens'}:raise ValueError('Truncated verifier response')
            verdict=parse_verdict(response.raw_text)
            base.update(verification_label=verdict['label'],verdict_reason=verdict['rationale'],evidence_strength='grounded_model_verdict')
            # The model judged the set jointly. Do not invent a single supporting
            # page or assign all passages one source URL.
            bundle={'text':' '.join(c['text'] for c in chunks),'page_title':'Combined retrieved passages',
                    'page_url':None,'sources':[{'page_title':c.get('page_title'),'page_url':c.get('page_url'),
                                               'chunk_id':c.get('chunk_id')} for c in chunks]}
            if verdict['label']=='supported':base['best_supporting_evidence']=bundle
            if verdict['label']=='contradicted':base['best_contradicting_evidence']=bundle
        except Exception as exc:
            base.update(verification_label='needs_manual_review',needs_manual_review=True,
                        verdict_reason='Grounded verification failed; answer requires review.',
                        error_type=type(exc).__name__)
        finally:
            base['verifier_latency_seconds']=time.perf_counter()-start
        if self.checkpoint:
            self.checkpoint.complete(request_key, base)
        return base

    def verify_record(self,record):
        verified=deepcopy(record)
        results=[]
        before=self.calls_made
        record_key = fingerprint(record)
        for index, evidence in enumerate(record.get('evidence_results',[])):
            item=dict(evidence)
            item['question']=item.get('question') or record.get('question','')
            if self.reference_date:
                item['reference_date'] = self.reference_date
            results.append(self.verify_claim(item, request_context={'record': record_key, 'claim_index': index}))
        verified['verification_results']=results
        counts=Counter(r['verification_label'] for r in results)
        verified['verification_summary']={k:counts[k] for k in
            ['supported','contradicted','insufficient_evidence','needs_manual_review','skipped_non_checkable']}
        verified['verification_summary']['total_verified_items']=len(results)
        verified['verification_config']={'backend':'grounded_llm','model_id':self.model_id,
            'temperature':0.,'max_completion_tokens':160,'max_calls_per_run':self.max_calls,
            'record_calls':self.calls_made-before,'cumulative_calls':self.calls_made,
            'call_count_kind':'attempted_model_requests',
            'max_chunks':self.max_chunks,'min_evidence_score':self.min_evidence_score,
            'confidence_kind':'not_calibrated','system_prompt':SYSTEM, 'reference_date':self.reference_date}
        verified['verification_config']['client_config'] = self.client_config
        verified['verification_config']['checkpointed'] = self.checkpoint is not None
        return verified
