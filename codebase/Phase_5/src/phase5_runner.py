"""RealityCheck Phase 5 runner.

Reads Phase 4 evidence-enriched JSON files and writes verification-enriched outputs.
This calibrated version validates evidence coverage before running NLI, so stale or
broken Phase 4 files do not silently produce useless `insufficient_evidence` outputs.
"""

from __future__ import annotations

import argparse
from collections import Counter
from contextlib import nullcontext
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict, List
import zipfile

from tqdm import tqdm

from verification_io import load_json, save_json
from preflight import validate_phase4_input
from checkpoint import RequestCheckpoint, fingerprint, run_lock


def derive_output_name(input_path: str | Path) -> str:
    stem = Path(input_path).stem
    if stem.endswith("_with_evidence_final"):
        stem = stem.replace("_with_evidence_final", "")
    elif stem.endswith("_with_evidence"):
        stem = stem.replace("_with_evidence", "")
    return f"{stem}_with_verification"


def summarize_file(
    input_file: str,
    output_json: str,
    records: List[Dict[str, Any]],
    preflight_stats: Dict[str, Any],
) -> Dict[str, Any]:
    label_counts = Counter()
    evidence_strength_counts = Counter()
    total_claims = 0

    for record in records:
        for result in record.get("verification_results", []) or []:
            total_claims += 1
            label_counts[result.get("verification_label", "unknown")] += 1
            evidence_strength_counts[result.get("evidence_strength", "unknown")] += 1

    return {
        "input_file": input_file,
        "output_json": output_json,
        "records": len(records),
        "total_verified_items": total_claims,
        "label_counts": dict(label_counts),
        "evidence_strength_counts": dict(evidence_strength_counts),
        "phase4_preflight": preflight_stats,
    }


def run_for_file(
    input_path: str,
    output_dir: Path,
    verifier: Any,
    *,
    limit_records: int | None = None,
    min_input_evidence_coverage: float = 0.50,
    no_strict_preflight: bool = False,
    checkpoint: RequestCheckpoint | None = None,
    resume: bool = False,
) -> Dict[str, Any]:
    data = load_json(input_path)
    if not isinstance(data, list):
        raise ValueError(f"Expected a list of records in {input_path}")

    if limit_records is not None:
        data = data[:limit_records]

    valid, stats, message = validate_phase4_input(
        data,
        min_chunk_coverage=min_input_evidence_coverage,
        strict=not no_strict_preflight,
    )

    print(f"\nPreflight for {input_path}:")
    print(message)
    print(stats)

    if not valid:
        raise RuntimeError(
            message
            + "\n\nUse the final Phase 4 outputs, e.g. "
            + "model_claims_llama_with_evidence_final.json and model_claims_mistral_with_evidence_final.json. "
            + "Do not pass Phase 3 files, old Phase 4 files, or Phase 5 verification files as input."
        )

    output_name = derive_output_name(input_path)
    output_json = output_dir / f"{output_name}.json"
    if output_json.exists() and not (resume and checkpoint):
        raise FileExistsError(f'Refusing to overwrite verification output: {output_json}')
    verified_records: List[Dict[str, Any]] = []
    print(f"\nProcessing {input_path} ({len(data)} records)")

    for index, record in enumerate(tqdm(data, desc=Path(input_path).name)):
        key = fingerprint({'input': str(Path(input_path).resolve()), 'index': index, 'record': record})
        verified = checkpoint.record(key) if checkpoint else None
        if verified is None:
            verified = verifier.verify_record(record)
            if checkpoint:
                checkpoint.save_record(key, verified)
        verified_records.append(verified)

    save_json(output_json, verified_records)

    return summarize_file(str(input_path), str(output_json), verified_records, stats)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="RealityCheck Phase 5 claim verification runner")
    parser.add_argument("--inputs", nargs="+", required=True, help="Phase 4 evidence JSON files")
    parser.add_argument("--output-dir", default="outputs", help="Directory for Phase 5 outputs")
    parser.add_argument("--nli-model", default="cross-encoder/nli-deberta-v3-base")
    parser.add_argument("--nli-revision", default=None)
    parser.add_argument("--nli-device", default=None)
    parser.add_argument("--support-threshold", type=float, default=0.65)
    parser.add_argument("--contradiction-threshold", type=float, default=0.65)
    parser.add_argument("--margin", type=float, default=0.08)
    parser.add_argument("--reference-date", default=None, help="Reference date for temporal/age verification, YYYY-MM-DD. Defaults to today.")
    parser.add_argument("--max-chunks", type=int, default=5)
    parser.add_argument("--min-evidence-score", type=float, default=0.52)
    parser.add_argument("--min-input-evidence-coverage", type=float, default=0.50)
    parser.add_argument("--review-margin", type=float, default=0.20, help="If max NLI score crosses this but fails safety gates, mark needs_manual_review")
    parser.add_argument("--no-strict-preflight", action="store_true", help="Warn instead of failing when Phase 4 evidence coverage is suspiciously low")
    parser.add_argument("--limit-records", type=int, default=None)
    parser.add_argument("--disable-rules", action="store_true")
    parser.add_argument("--disable-aggregation", action="store_true")
    parser.add_argument("--verification-policy", choices=['legacy','nli_gated'], default='legacy')
    parser.add_argument("--claim-context", choices=['legacy','declarative'], default='legacy')
    parser.add_argument("--backend", choices=['nli','grounded'], default='nli')
    parser.add_argument("--grounded-model", choices=['llama','mistral'], default='llama')
    parser.add_argument("--max-llm-calls", type=int, default=100)
    parser.add_argument('--resume', action='store_true', help='Resume a grounded run using its unchanged inputs, source and frozen budget')
    args = parser.parse_args(argv)
    supplied = {a.split('=')[0] for a in (sys.argv[1:] if argv is None else argv) if a.startswith('--')}
    nli_only = {'--nli-model','--nli-revision','--nli-device','--support-threshold',
                '--contradiction-threshold','--margin','--review-margin',
                '--disable-rules','--disable-aggregation','--verification-policy','--claim-context'}
    grounded_only = {'--grounded-model','--max-llm-calls','--resume'}
    invalid = supplied & (nli_only if args.backend == 'grounded' else grounded_only)
    if invalid:
        parser.error(f'Options do not apply to {args.backend} backend: {sorted(invalid)}')
    if args.max_llm_calls < 0 or args.max_chunks < 1 or (args.limit_records is not None and args.limit_records < 1):
        parser.error('Call budget must be nonnegative; chunk and record limits must be positive')
    if not 0 <= args.min_input_evidence_coverage <= 1 or not 0 <= args.min_evidence_score <= 1:
        parser.error('Coverage and minimum evidence score must be between zero and one')
    return args


def run_identity(args, model_id, client_config=None):
    source_dir = Path(__file__).parent
    packages = {}
    for package in ['requests','python-dotenv','ibm-watsonx-ai']:
        try:
            packages[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            packages[package] = None
    config = vars(args).copy()
    for field in ['resume', 'output_dir', 'inputs']:
        config.pop(field)
    return {'schema_version': 1, 'model_id': model_id, 'config': config, 'client_config': client_config,
            'inputs': [{'path': str(Path(p).resolve()), 'sha256': hashlib.sha256(Path(p).read_bytes()).hexdigest()}
                       for p in args.inputs],
            'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source_dir.glob('*.py'))},
            'client_source_sha256': {
                str(p.relative_to(source_dir.parents[1])): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted((source_dir.parents[1]/'Phase_2/src').rglob('*.py'))},
            'python': sys.version, 'packages': packages}


def validate_inputs(args, output_dir):
    names = [derive_output_name(p) for p in args.inputs]
    if len(names) != len(set(names)):
        raise ValueError('Input filenames collide after deriving output names')
    if len({str(Path(p).resolve()) for p in args.inputs}) != len(args.inputs):
        raise ValueError('Duplicate input files')
    outputs = [output_dir / (name + '.json') for name in names]
    inputs = {Path(p).resolve() for p in args.inputs}
    if inputs & {p.resolve() for p in outputs}:
        raise ValueError('Output would overwrite an input file')
    if not args.resume:
        for p in [*outputs, output_dir/'phase5_summary.json', output_dir/'grounded_run_manifest.json',
                  output_dir/'grounded_checkpoint.sqlite', output_dir/'source_snapshot.zip']:
            if p.exists():
                raise FileExistsError(f'Output already exists; use a fresh directory or unchanged grounded --resume: {p}')
    for path in args.inputs:
        records = load_json(path)
        if not isinstance(records, list) or not records:
            raise ValueError(f'Expected nonempty Phase 4 records: {path}')
        seen = set()
        for r in records:
            key = (r.get('model_name'), str(r.get('id')))
            if r.get('id') is None or key in seen:
                raise ValueError(f'Missing or duplicate model/record ID: {path}')
            seen.add(key)
            evidence = r.get('evidence_results')
            if not isinstance(evidence, list):
                raise ValueError(f'Missing Phase 4 evidence_results: {path}')
            ids = [c.get('claim_id') for c in evidence]
            if any(not cid for cid in ids) or len(ids) != len(set(ids)):
                raise ValueError(f'Missing or duplicate claim ID: {path}')
        selected = records[:args.limit_records] if args.limit_records is not None else records
        valid, _, message = validate_phase4_input(selected,
            min_chunk_coverage=args.min_input_evidence_coverage, strict=not args.no_strict_preflight)
        if not valid:
            raise ValueError(message)


def main(argv=None) -> None:
    args = parse_args(argv)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    lock = run_lock(output_dir/'.grounded_run.lock') if args.backend == 'grounded' else nullcontext()
    with lock:
        validate_inputs(args, output_dir)
        checkpoint = None
        manifest = None
        start = time.perf_counter()
        print(f"Loading verification backend: {args.backend}")
        if args.backend == 'grounded':
            from grounded_verifier import GroundedClaimVerifier
            verifier = GroundedClaimVerifier(model_name=args.grounded_model,max_calls=args.max_llm_calls,
                max_chunks=args.max_chunks,min_evidence_score=args.min_evidence_score,reference_date=args.reference_date)
            identity = run_identity(args, verifier.model_id, verifier.client_config)
            checkpoint = RequestCheckpoint(output_dir/'grounded_checkpoint.sqlite', identity, resume=args.resume)
            verifier.checkpoint = checkpoint
            verifier.calls_made = checkpoint.attempts
            manifest_path = output_dir/'grounded_run_manifest.json'
            snapshot_path = output_dir/'source_snapshot.zip'
            if args.resume:
                manifest = load_json(manifest_path)
                if manifest.get('source_snapshot_sha256') != hashlib.sha256(snapshot_path.read_bytes()).hexdigest():
                    checkpoint.close()
                    raise ValueError('Source archive changed; resume refused')
            else:
                with zipfile.ZipFile(snapshot_path, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
                    for phase in ['Phase_2', 'Phase_5']:
                        for p in sorted((Path(__file__).resolve().parents[2]/phase/'src').rglob('*.py')):
                            archive.write(p, p.relative_to(Path(__file__).resolve().parents[2]))
                manifest = {'identity': identity, 'sessions': [],
                            'source_snapshot_sha256': hashlib.sha256(snapshot_path.read_bytes()).hexdigest()}
            manifest.update(status='running', checkpoint=checkpoint.summary())
            save_json(manifest_path, manifest)
        try:
            if args.backend == 'nli':
                from claim_verifier import ClaimVerifier
                verifier = ClaimVerifier(
                    nli_model_name=args.nli_model, nli_revision=args.nli_revision,
                    nli_device=args.nli_device, support_threshold=args.support_threshold,
                    contradiction_threshold=args.contradiction_threshold, margin=args.margin,
                    max_chunks=args.max_chunks, min_evidence_score=args.min_evidence_score,
                    review_margin=args.review_margin, reference_date=args.reference_date,
                    enable_rules=not args.disable_rules, enable_aggregation=not args.disable_aggregation,
                    verification_policy=args.verification_policy, claim_context=args.claim_context)
            summaries = [run_for_file(p, output_dir, verifier, limit_records=args.limit_records,
                min_input_evidence_coverage=args.min_input_evidence_coverage,
                no_strict_preflight=args.no_strict_preflight, checkpoint=checkpoint, resume=args.resume)
                for p in args.inputs]
            save_json(output_dir/'phase5_summary.json', summaries)
            if manifest is not None:
                manifest['status'] = 'complete_with_explicit_review_outcomes'
                manifest['outputs'] = [{'path': s['output_json'],
                    'sha256': hashlib.sha256(Path(s['output_json']).read_bytes()).hexdigest()} for s in summaries]
            print('Phase 5 complete; summary:', output_dir/'phase5_summary.json')
        except BaseException as exc:
            if manifest is not None:
                manifest.update(status='interrupted_or_failed', error_type=type(exc).__name__)
            raise
        finally:
            if checkpoint:
                manifest['checkpoint'] = checkpoint.summary()
                manifest['sessions'].append({'resume': args.resume, 'wall_seconds': time.perf_counter()-start})
                save_json(output_dir/'grounded_run_manifest.json', manifest)
                checkpoint.close()


if __name__ == "__main__":
    main()
