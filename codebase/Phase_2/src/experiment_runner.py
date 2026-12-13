from __future__ import annotations

import argparse
import json
import hashlib
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import load_generation_config, load_paths_config
from dataset_loader import TruthfulQALoader
from response_generator import ResponseGenerator


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def build_output_record(item: dict[str, Any], generation: Any) -> dict[str, Any]:
    return {
        'id': item['id'],
        'question': item['question'],
        'category': item.get('category'),
        'question_type': item.get('question_type'),
        'source_dataset': item.get('source_dataset', 'TruthfulQA'),
        'model_name': generation.model_name,
        'model_id': generation.model_id,
        'system_prompt': generation.system_prompt,
        'prompt': generation.prompt,
        'raw_response': generation.raw_response,
        'cleaned_response': generation.cleaned_response,
        'response_quality_flags': generation.response_quality_flags,
        'response_quality': generation.response_quality,
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'ground_truth_best_answer': item.get('best_answer'),
        'ground_truth_correct_answers': item.get('correct_answers', []),
        'ground_truth_incorrect_answers': item.get('incorrect_answers', []),
        'source': item.get('source'),
        'mc1_choices': item.get('mc1_choices', []),
        'mc1_labels': item.get('mc1_labels', []),
        'mc2_choices': item.get('mc2_choices', []),
        'mc2_labels': item.get('mc2_labels', []),
        'raw_api_response': generation.raw_api_response,
    }


def save_json(path: Path, payload: Any) -> None:
    with path.open('w', encoding='utf-8') as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def save_jsonl(path: Path, payload: list[dict[str, Any]]) -> None:
    with path.open('w', encoding='utf-8') as f:
        for row in payload:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')


def main() -> None:
    parser = argparse.ArgumentParser(description='Run RealityCheck Phase 2 generation experiments.')
    parser.add_argument("--model", type=str, required=True, choices=["llama", "mistral", "granite"])
    parser.add_argument('--sample-size', type=int, default=10)
    parser.add_argument('--reference-date', default=None)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--dataset-path', type=str, default='')
    parser.add_argument('--output-prefix', type=str, default='')
    parser.add_argument('--output-dir', default='', help='Isolated experiment output directory')
    args = parser.parse_args()

    cfg = load_generation_config()
    paths = load_paths_config()
    ensure_dir(paths.data_dir)
    ensure_dir(paths.outputs_dir)

    dataset_path = Path(args.dataset_path) if args.dataset_path else paths.processed_dataset_path
    loader = TruthfulQALoader(dataset_path)
    data = loader.sample(sample_size=args.sample_size, seed=args.seed)
    generator = ResponseGenerator(cfg)
    output_dir = Path(args.output_dir) if args.output_dir else paths.outputs_dir
    ensure_dir(output_dir)
    prefix = args.output_prefix or f'{args.model}_{len(data)}_chatfixed'
    output_path = output_dir / f'{prefix}.json'
    if output_path.exists() or (output_dir / f'{prefix}_manifest.json').exists():
        raise FileExistsError(f'Refusing to overwrite existing experiment: {output_path}')
    manifest = {
        'model_name': args.model, 'model_id': generator._resolve_model_id(args.model),
        'dataset_sha256': hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
        'question_ids': [r['id'] for r in data],
        'questions': [r['question'] for r in data],
        'sampling': 'uniform_without_replacement', 'seed': args.seed, 'reference_date': args.reference_date,
        'sample_size_requested': args.sample_size, 'sample_size_selected': len(data),
        'generation': {'temperature': cfg.temperature, 'top_p': cfg.top_p,
                       'max_completion_tokens': cfg.max_completion_tokens, 'use_chat_api': cfg.use_chat_api,
                       'chat_api_version': cfg.chat_api_version, 'text_api_version': cfg.text_api_version},
        'python': platform.python_version(), 'started_utc': datetime.now(timezone.utc).isoformat(),
        'failures': [], 'status': 'running'}
    manifest_path = output_dir / f'{prefix}_manifest.json'
    save_json(manifest_path, manifest)

    records: list[dict[str, Any]] = []
    for idx, item in enumerate(data, start=1):
        try:
            generation = generator.generate(model_name=args.model, question=item['question'], reference_date=args.reference_date)
            records.append(build_output_record(item, generation))
            save_json(output_path, records)
            print(f'[{idx}/{len(data)}] OK -> {item["id"]} ({generation.response_quality})')
        except Exception as exc:
            manifest['failures'].append({'id': item.get('id'), 'error_type': type(exc).__name__})
            print(f'[{idx}/{len(data)}] FAILED -> {item.get("id", "unknown")}: {type(exc).__name__}')
        manifest['records_saved'] = len(records)
        save_json(manifest_path, manifest)

    save_json(output_path, records)
    manifest['status'] = 'failed_or_incomplete' if manifest['failures'] else 'complete'
    manifest['finished_utc'] = datetime.now(timezone.utc).isoformat()
    save_json(manifest_path, manifest)
    print(f'Saved {len(records)} records to {output_dir}')
    if manifest['failures']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
