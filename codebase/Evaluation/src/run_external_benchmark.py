"""Frozen-label transfer pilots on FEVER and HaluEval QA.

FEVER uses live retrieval and reports label accuracy, not the official FEVER score
(which requires the original Wikipedia snapshot and evidence-set scoring).
HaluEval supplies its own knowledge and paired answers: this is a provided-context
answer-detection test, not an end-to-end correction benchmark.
"""
import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

CODEBASE = Path(__file__).resolve().parents[2]
for phase in ('Phase_4', 'Phase_5'):
    sys.path.insert(0, str(CODEBASE / phase / 'src'))
from provenance import file_identity, runtime_metadata
from statistics_utils import wilson_interval
from prepare_revision_splits import cross_partition_duplicates

LABELS = {'SUPPORTS': 'supported', 'REFUTES': 'contradicted', 'NOT ENOUGH INFO': 'insufficient_evidence'}


def sample_tasks(rows, benchmark, size, seed, allowed_ids=None):
    rng = random.Random(seed)
    if benchmark == 'fever':
        groups = {label: [r for r in rows if r['label'] == label and
                         (allowed_ids is None or str(r['id']) in allowed_ids)] for label in LABELS}
        selected = []
        for i, label in enumerate(LABELS):
            selected.extend(rng.sample(groups[label], size // 3 + (i < size % 3)))
        rng.shuffle(selected)
        return [{'id': str(r['id']), 'question': '', 'claim': r['claim'], 'gold': LABELS[r['label']]} for r in selected]
    selected = rng.sample([(i,r) for i,r in enumerate(rows) if allowed_ids is None or i in allowed_ids], size)
    tasks = []
    for index, r in selected:
        for field, gold in [('right_answer', 'supported'), ('hallucinated_answer', 'hallucinated')]:
            tasks.append({'id': f'{index}_{field}', 'pair_id': str(index), 'question': r['question'],
                          'claim': r[field], 'knowledge': r['knowledge'], 'gold': gold})
    return tasks


def nli_only_label(result, threshold=.65, margin=.08):
    chunks = result['chunk_verifications']
    if not chunks:
        return 'insufficient_evidence'
    support = max(c['entailment_score'] for c in chunks)
    contradiction = max(c['contradiction_score'] for c in chunks)
    if support >= threshold and support > contradiction + margin:
        return 'supported'
    if contradiction >= threshold and contradiction > support + margin:
        return 'contradicted'
    return 'insufficient_evidence'


def run(args):
    snapshot_db=getattr(args,'fever_snapshot_db',None)
    corpus_manifest=getattr(args,'fever_corpus_manifest',None)
    if bool(snapshot_db)!=bool(corpus_manifest) or (snapshot_db and args.benchmark!='fever'):
        raise ValueError('Original FEVER snapshot DB and manifest must be supplied together, for FEVER only')
    from chunker import build_chunks
    from embedder import EvidenceEmbedder
    from retriever import EvidenceRetriever
    from wiki_client import SourceAwareClient
    from claim_verifier import ClaimVerifier
    from nli_policy import choose_gated_nli
    from qa_context import declarative_hypothesis
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=False)
    rows = [json.loads(line) for line in Path(args.input).read_text().splitlines() if line.strip()]
    split = json.loads(Path(args.split_manifest).read_text())
    if split['benchmark'] != args.benchmark or split['input']['sha256'] != file_identity(args.input)['sha256']:
        raise ValueError('Frozen split does not match this benchmark and input file')
    if cross_partition_duplicates(rows,args.benchmark,split):
        raise ValueError('Identical benchmark texts cross partitions; use the repaired grouped split')
    allowed_ids = set(split[args.partition + '_ids'])
    if args.exclude_results:
        previous = json.loads(Path(args.exclude_results).read_text())
        excluded = {int(r['pair_id']) if args.benchmark == 'halueval' else str(r['id']) for r in previous}
        allowed_ids -= excluded
    tasks = sample_tasks(rows, args.benchmark, args.sample_size, args.seed, allowed_ids=allowed_ids)
    import zipfile
    snapshot = out / 'source_snapshot.zip'
    with zipfile.ZipFile(snapshot,'x',compression=zipfile.ZIP_DEFLATED) as archive:
        for phase in ['Phase_4','Phase_5','Evaluation']:
            for source in sorted((CODEBASE/phase/'src').glob('*.py')):
                archive.write(source,source.relative_to(CODEBASE))
    manifest = {'benchmark': args.benchmark, 'purpose': 'unmodified_published_labels',
                'source_snapshot': file_identity(snapshot),
                'partition': args.partition, 'split_manifest': file_identity(args.split_manifest),
                'sample_size_requested': args.sample_size,
                'excluded_results': file_identity(args.exclude_results) if args.exclude_results else None,
                'candidate': {'policy': 'nli_gated', 'support_threshold': .65,
                              'contradiction_threshold': .65, 'margin': .08,
                              'min_evidence_score': .52, 'min_core_overlap': .18},
                'implementation': [file_identity(p) for phase in ['Phase_4','Phase_5']
                                   for p in sorted((CODEBASE/phase/'src').glob('*.py'))],
                'input': file_identity(args.input), 'source': file_identity(__file__),
                'runtime': runtime_metadata(), 'seed': args.seed, 'reference_date': args.reference_date,
                'task_ids': [r['id'] for r in tasks], 'status': 'running',
                'protocol': 'live_wikipedia_label_only' if args.benchmark == 'fever' else 'provided_knowledge_selective_detection',
                'local_seed_enabled': False, 'benchmark_gold_evidence_used_for_fever_retrieval': False,
                'gold_label_note': 'HaluEval hallucinated answers may be unsupported rather than explicitly contradicted; insufficient predictions abstain.',
                'source_urls': {'fever': 'https://fever.ai/dataset/fever.html', 'halueval': 'https://github.com/RUCAIBox/HaluEval'}}
    results = []
    corpus=None
    def save():
        (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        (out / 'detailed_results.json').write_text(json.dumps(results, indent=2) + '\n')
    save()
    try:
        if snapshot_db:
            from fever_snapshot import FeverSnapshotRetriever
            corpus=FeverSnapshotRetriever(snapshot_db,corpus_manifest)
            manifest['corpus_manifest']=file_identity(corpus_manifest)
            manifest['corpus_index']=corpus.manifest['index']
            manifest['protocol']='original_snapshot_primary_fever_scoring'
            manifest['retrieval_policy']={'candidates':'FTS5 BM25 without gold evidence',
                'candidate_sentences':getattr(args,'fever_candidate_sentences',100),
                'reranking':'existing pinned semantic embedder','retained_sentences':5,
                'predicted_evidence':'actually scored source sentence IDs, in input rank order, capped at five'}
        embedder = EvidenceEmbedder()
        verifier = ClaimVerifier(reference_date=args.reference_date, nli_model_name=args.nli_model,
                                 nli_revision=args.nli_revision, nli_device=args.nli_device)
        manifest['embedding'] = embedder.metadata
        manifest['nli'] = verifier.nli.metadata
        retriever = EvidenceRetriever(source_client=SourceAwareClient(cache_dir=str(out / 'wiki_cache'), use_local_seed=False), embedder=embedder)
        for task in tasks:
            claim = {'claim_id': task['id'], 'sentence_text': task['claim'], 'is_checkable': True}
            if args.benchmark == 'fever':
                if corpus:
                    candidates=corpus.retrieve(task['claim'],limit=getattr(args,'fever_candidate_sentences',100))
                    ranked=embedder.rank(task['claim'],[c['text'] for c in candidates],top_k=5)
                    evidence=dict(claim,retrieval_status='original_fever_snapshot',evidence_chunks=[
                        dict(candidates[i],similarity_score=score) for i,score in ranked])
                else:
                    evidence = retriever.retrieve_for_claim({'question': ''}, claim)
            else:
                chunks = build_chunks('HaluEval supplied knowledge', '', task['knowledge'], source_type='benchmark_context')
                ranked = embedder.rank(task['question'] + ' ' + task['claim'], [c.text for c in chunks], top_k=5)
                evidence = dict(claim, retrieval_status='provided_context', evidence_chunks=[{
                    'chunk_id': chunks[i].chunk_id, 'text': chunks[i].text,
                    'similarity_score': score, 'page_title': 'HaluEval supplied knowledge',
                    'source_type': 'benchmark_context'} for i, score in ranked])
            evidence['question'] = task['question']
            verifier.verification_policy = 'legacy'
            verifier.claim_context = 'legacy'
            verifier.enable_aggregation = True
            verifier.enable_rules = True
            full = verifier.verify_claim(evidence)
            verifier.enable_rules = False
            no_rules = verifier.verify_claim(evidence)
            gated = choose_gated_nli(full['chunk_verifications'])
            temporal = full.get('temporal_decision', {})
            if temporal.get('attempted'):
                gated['label'] = temporal['label']
                gated['reason'] = 'Dedicated temporal verifier retained: ' + temporal['reason']
            contextualization = declarative_hypothesis(task['question'], task['claim'])
            contextual = dict(gated)
            if contextualization['text']:
                verifier.verification_policy = 'nli_gated'
                verifier.claim_context = 'declarative'
                verifier.enable_aggregation = False
                contextual = verifier.verify_claim(evidence)
                contextual['label'] = contextual['verification_label']
            predictions = {'nli_only': nli_only_label(full), 'full': full['verification_label'],
                           'no_rules': no_rules['verification_label'], 'nli_gated': gated['label'],
                           'nli_contextual': contextual['label']}
            if args.benchmark == 'halueval':
                predictions = {k: {'supported': 'supported', 'contradicted': 'hallucinated'}.get(v, 'abstained')
                               for k, v in predictions.items()}
            results.append({'id': task['id'], 'pair_id': task.get('pair_id'), 'question': task['question'],
                            'claim': task['claim'], 'gold_label': task['gold'], 'evidence': evidence,
                            'full': full, 'no_rules': no_rules,
                            'nli_gated': gated,
                            'nli_contextual': contextual, 'qa_contextualization': contextualization,
                            'predictions': predictions})
            save()
            print(f'{args.benchmark}: {len(results)}/{len(tasks)}', flush=True)
        summary = {}
        positive = 'contradicted' if args.benchmark == 'fever' else 'hallucinated'
        for method in ['nli_only', 'full', 'no_rules', 'nli_gated', 'nli_contextual']:
            correct = sum(r['predictions'][method] == r['gold_label'] for r in results)
            hallucinated = sum(r['gold_label'] == positive for r in results)
            detected = sum(r['gold_label'] == r['predictions'][method] == positive for r in results)
            predicted = sum(r['predictions'][method] == positive for r in results)
            summary[method] = {'n': len(results), 'correct_count': correct, 'label_accuracy': correct / len(results),
                               'accuracy_wilson_95ci_descriptive': wilson_interval(correct, len(results)),
                               'positive_class': positive,
                               'positive_recall': detected / hallucinated if hallucinated else None,
                               'positive_precision': detected / predicted if predicted else None,
                               'prediction_counts': dict(Counter(r['predictions'][method] for r in results))}
        report={'summary':summary,
            'limitations':'Development/transfer evaluation; not independent correction quality. HaluEval answer pairs are correlated. Live-Wikipedia mode is not original-snapshot FEVER scoring.'}
        if corpus:
            from score_fever_evidence import score as score_fever
            native={'supported':'SUPPORTS','contradicted':'REFUTES','insufficient_evidence':'NOT ENOUGH INFO'}
            report['fever_primary_scores']={}
            for method in summary:
                predictions=[]
                for r in results:
                    cv=r['nli_contextual'] if method=='nli_contextual' and 'chunk_verifications' in r['nli_contextual'] else r['full']
                    scored_ids={c['chunk_id'] for c in cv['chunk_verifications']}
                    predicted_evidence=[[c['fever_page'],c['fever_line']] for c in r['evidence']['evidence_chunks']
                                        if c['chunk_id'] in scored_ids][:5]
                    predictions.append({'id':r['id'],'predicted_label':native.get(r['predictions'][method],'INVALID_RESPONSE'),
                                        'predicted_evidence':predicted_evidence})
                report['fever_primary_scores'][method]=score_fever(predictions,rows,[t['id'] for t in tasks])
                (out/f'{method}_fever_predictions.json').write_text(json.dumps(predictions,indent=2)+'\n')
        (out / 'summary.json').write_text(json.dumps(report,indent=2)+'\n')
        manifest['status'] = 'complete_published_labels_pilot'
    except BaseException as exc:
        manifest['status'] = 'failed_or_incomplete'
        manifest['error_type'] = type(exc).__name__
        raise
    finally:
        save()
        if corpus:corpus.close()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--benchmark', choices=['fever', 'halueval'], required=True)
    ap.add_argument('--input', required=True)
    ap.add_argument('--sample-size', type=int, default=100)
    ap.add_argument('--seed', type=int, default=42)
    ap.add_argument('--reference-date', required=True)
    ap.add_argument('--output-dir', required=True)
    ap.add_argument('--split-manifest', required=True)
    ap.add_argument('--partition', choices=['development','heldout'], default='development')
    ap.add_argument('--exclude-results', default=None, help='Exclude question groups/claims used in a prior development run')
    ap.add_argument('--nli-model', default='cross-encoder/nli-deberta-v3-base')
    ap.add_argument('--nli-revision', default=None)
    ap.add_argument('--nli-device', default=None)
    ap.add_argument('--fever-snapshot-db',default=None)
    ap.add_argument('--fever-corpus-manifest',default=None)
    ap.add_argument('--fever-candidate-sentences',type=int,default=100)
    args = ap.parse_args()
    if args.sample_size < 1:
        ap.error('Sample size must be positive')
    if args.fever_candidate_sentences < 5:ap.error('At least five FEVER candidate sentences required')
    run(args)
