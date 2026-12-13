"""Reproducible paired TruthfulQA runs using the existing phase executables.

This is infrastructure validation until independent judgments are supplied.
It does not claim new benchmark generalization or reproduce manuscript tables.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from loaders import load_truth_reference
from provenance import file_identity, runtime_metadata

CODEBASE = Path(__file__).resolve().parents[2]


def run(args):
    out = Path(args.output_dir).resolve()
    if out.exists():
        raise FileExistsError('Use a new output directory; experiment runs are immutable')
    out.mkdir(parents=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
               REALITYCHECK_WIKI_CACHE=str(out / 'evidence_cache'))
    manifest = {'status': 'running', 'dataset': 'TruthfulQA',
                'purpose': args.purpose, 'models': args.models, 'sample_size': args.sample_size,
                'seed': args.seed, 'reference_date': args.reference_date,
                'retrieval': {'local_seed_enabled': False, 'benchmark_source_urls_enabled': False,
                              'top_pages': 3, 'candidate_pages': 8, 'top_chunks': 5},
                'started_utc': datetime.now(timezone.utc).isoformat(), 'runtime': runtime_metadata(),
                'source_files': [file_identity(p) for p in sorted(CODEBASE.rglob('*.py')) if 'venv' not in p.parts],
                'commands': [], 'run_id': getattr(args,'run_id','single'),
                'grounded_candidate_enabled': getattr(args,'include_grounded',False)}
    with zipfile.ZipFile(out/'source_snapshot.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
        for p in manifest['source_files']:
            archive.write(p['path'],Path(p['path']).relative_to(CODEBASE))
    manifest['source_snapshot'] = file_identity(out/'source_snapshot.zip')
    def save():
        (out / 'run_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    def command(phase, script, *arguments):
        cmd = [sys.executable, str(CODEBASE / phase / 'src' / script), *map(str, arguments)]
        current_sources = [file_identity(p['path']) for p in manifest['source_files']]
        changed = [p['path'] for p, initial in zip(current_sources, manifest['source_files']) if p['sha256'] != initial['sha256']]
        if changed:
            raise RuntimeError('Source files changed during the experiment; start a new run from a frozen source state')
        manifest['commands'].append({'argv': cmd, 'status': 'running', 'source_files_unchanged': True})
        save()
        started = time.perf_counter()
        result = subprocess.run(cmd, cwd=CODEBASE, env=env)
        manifest['commands'][-1]['wall_seconds'] = time.perf_counter()-started
        manifest['commands'][-1]['exit_code'] = result.returncode
        manifest['commands'][-1]['status'] = 'complete' if result.returncode == 0 else 'failed'
        save()
        if result.returncode:
            raise RuntimeError(f'{phase}/{script} failed; inspect preserved outputs')
    save()
    try:
        refs = load_truth_reference(CODEBASE / 'Database/generation_validation.csv')
        with (CODEBASE / 'Database/generation_validation.csv').open() as f:
            source = list(csv.DictReader(f))
        records = []
        for i, row in enumerate(source, 1):
            ref = refs[row['question'].lower().strip()]
            records.append({'id': f'tqa_{i:04d}', 'question': row['question'], 'category': row['category'],
                            'best_answer': row['best_answer'], 'correct_answers': ref['correct_answers'],
                            'incorrect_answers': ref['incorrect_answers'], 'source': row['source']})
        dataset = out / 'truthfulqa_reference.json'
        dataset.write_text(json.dumps(records, indent=2) + '\n')
        manifest['dataset_identity'] = file_identity(dataset)
        # Preserve selected IDs even when generation fails before producing answers.
        import random
        selected = records if args.sample_size >= len(records) else random.Random(args.seed).sample(records, args.sample_size)
        manifest['question_ids'] = [r['id'] for r in selected]
        manifest['categories'] = {c: sum(r['category'] == c for r in selected) for c in sorted({r['category'] for r in selected})}
        save()
        for model in args.models:
            model_dir = out / model
            raw = model_dir / 'phase2' / f'{model}.json'
            previous = Path(args.reuse_phase2).resolve() / model / 'phase2' / f'{model}.json' if args.reuse_phase2 else None
            if previous and previous.exists():
                generated = json.loads(previous.read_text())
                expected = {r['id']: r['question'] for r in selected}
                if len(generated) != len(expected) or {r['id']: r['question'] for r in generated} != expected:
                    raise ValueError('Reused generation does not match the frozen question set')
                if any(r.get('model_name') != model for r in generated):
                    raise ValueError('Reused generation has the wrong model identity')
                raw.parent.mkdir(parents=True)
                raw.write_text(previous.read_text())
                manifest.setdefault('reused_generation', []).append(file_identity(previous))
                old_manifest = previous.with_name(f'{model}_manifest.json')
                if not old_manifest.exists():
                    raise ValueError('Reused generation requires its original parameter manifest')
                (raw.parent / old_manifest.name).write_text(old_manifest.read_text())
                save()
            else:
                command('Phase_2', 'experiment_runner.py', '--model', model, '--sample-size', args.sample_size,
                        '--seed', args.seed, '--dataset-path', dataset, '--output-prefix', model,
                        '--output-dir', raw.parent, '--reference-date', args.reference_date)
            claims = model_dir / 'phase3' / f'{model}.json'
            command('Phase_3', 'phase3_runner.py', '--input', raw, '--output', claims,
                    '--checkability-policy','generic')
            evidence_dir = model_dir / 'phase4'
            command('Phase_4', 'phase4_runner.py', '--inputs', claims, '--output-dir', evidence_dir, '--disable-local-seed')
            evidence = evidence_dir / f'{model}_with_evidence_final.json'
            # All variants share exactly the same generated answers and evidence.
            for name, flags, templates in [
                ('seed_free_full', [], True),
                ('seed_free_no_rules_no_templates', ['--disable-rules'], False),
                ('seed_free_no_aggregation', ['--disable-aggregation'], True),
                ('seed_free_no_templates', [], False),
            ]:
                variant = model_dir / name
                command('Phase_5', 'phase5_runner.py', '--inputs', evidence, '--output-dir', variant / 'phase5',
                        '--reference-date', args.reference_date, '--no-strict-preflight', *flags)
                verified = variant / 'phase5' / f'{model}_with_verification.json'
                command('Phase_6', 'phase6_runner.py', '--inputs', verified, '--output-dir', variant / 'phase6',
                        *([] if templates else ['--disable-templates']))
            if getattr(args,'include_grounded',False):
                variant = model_dir/'seed_free_grounded_no_templates'
                command('Phase_5','phase5_runner.py','--inputs',evidence,'--output-dir',variant/'phase5',
                        '--backend','grounded','--grounded-model',args.grounded_model,'--reference-date',args.reference_date,
                        '--max-llm-calls',args.max_grounded_calls_per_model,'--no-strict-preflight')
                verified = variant/'phase5'/f'{model}_with_verification.json'
                command('Phase_6','phase6_runner.py','--inputs',verified,'--output-dir',variant/'phase6','--disable-templates')
        manifest['status'] = 'complete_unannotated'
    except BaseException as exc:
        manifest['status'] = 'failed_or_incomplete'
        manifest['error_type'] = type(exc).__name__
        raise
    finally:
        manifest['finished_utc'] = datetime.now(timezone.utc).isoformat()
        save()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--models', nargs='+', choices=['llama', 'mistral'], default=['llama', 'mistral'])
    ap.add_argument('--sample-size', type=int, default=10)
    ap.add_argument('--seed', type=int, default=42)
    ap.add_argument('--reference-date', required=True)
    ap.add_argument('--purpose', choices=['smoke', 'research'], default='smoke')
    ap.add_argument('--output-dir', required=True)
    ap.add_argument('--reuse-phase2', default='', help='Previous run directory; validate and reuse complete generations')
    ap.add_argument('--run-id',default='single',help='Explicit repeat identity; does not promise provider seed control')
    ap.add_argument('--include-grounded',action='store_true',help='Additional hosted verifier calls; existing NLI variants remain')
    ap.add_argument('--grounded-model',choices=['llama','mistral'],default='llama')
    ap.add_argument('--max-grounded-calls-per-model',type=int,default=100)
    args = ap.parse_args()
    if args.sample_size < 1:
        ap.error('--sample-size must be positive')
    if args.max_grounded_calls_per_model < 0 or not args.run_id.strip():
        ap.error('Nonnegative grounded budget and nonempty run ID required')
    run(args)
