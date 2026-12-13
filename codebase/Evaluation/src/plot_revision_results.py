"""Reproduce development figures from saved predictions; no inference or tuning.

Run from any directory with the project Python and --output-dir pointing to a
new directory. Each figure is exported as PNG, vector PDF and SVG. JSON contains
all plotted values and input identities. No manuscript artifact is overwritten.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import sys

os.environ.setdefault('MPLCONFIGDIR', '/private/tmp/realitycheck-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
from matplotlib.ticker import PercentFormatter

from analyze_grounded_verifier import analyze, project
from provenance import file_identity
from grouped_inference import clustered_accuracy_intervals

EVALUATION = Path(__file__).resolve().parents[1]
METHODS = ['full', 'no_rules', 'nli_only', 'nli_gated', 'nli_contextual',
           'grounded_llm', 'escalation_replay']
LABELS = {'full': 'Legacy verifier', 'no_rules': 'Rules disabled',
          'nli_only': 'NLI only', 'nli_gated': 'Gated NLI',
          'nli_contextual': 'Context-aware NLI',
          'grounded_llm': 'Grounded Llama', 'escalation_replay': 'Escalation replay*'}
COLORS = {'full': '#718096', 'no_rules': '#a0aec0', 'nli_only': '#4c78a8',
          'nli_gated': '#729ece', 'nli_contextual': '#72b7b2',
          'grounded_llm': '#16836c', 'escalation_replay': '#d49436'}
METRICS = {'selective': 'Selective label accuracy',
           'binary_faithfulness': 'Binary faithfulness accuracy'}
FOOT = ('HaluEval supplied-context detection | Development only; not corrected-answer accuracy or held-out confirmation.\n'
        'Each sample: 40 question groups / 80 paired answers. *Replay is offline, not a live cascade.')


def load_run(path):
    rows = json.loads((path / 'detailed_results.json').read_text())
    analysis = json.loads((path / 'paired_analysis.json').read_text())
    # Refuse stale summaries rather than plotting values disconnected from data.
    if analysis != analyze(path):
        raise ValueError(f'Stale paired analysis: {path}')
    groups = defaultdict(list)
    for row in rows:
        groups[row['pair_id']].append(row)
    if len(groups) != 40 or len(rows) != 80 or len({r['id'] for r in rows}) != 80:
        raise ValueError('Expected 40 complete, unique paired question groups')
    for group in groups.values():
        if Counter(r['gold_label'] for r in group) != {'supported': 1, 'hallucinated': 1}:
            raise ValueError('Missing or duplicate paired gold condition')
        if len({r['question'] for r in group}) != 1:
            raise ValueError('Question mismatch inside pair')
    output = {'analysis': analysis, 'metrics': {}, 'confusion': {}}
    for metric in METRICS:
        projected = project(rows, metric)
        intervals = clustered_accuracy_intervals(projected,METHODS)
        output['metrics'][metric] = {
            m: dict(analysis['methods'][metric][m],
                    question_bootstrap_accuracy_95ci=intervals[m])
            for j, m in enumerate(METHODS)}
        output['confusion'][metric] = {}
        for m in METHODS:
            matrix = [[sum(r['gold_label'] == gold and r['predictions'][m] == pred for r in projected)
                       for pred in ['supported', 'hallucinated', 'abstained', 'invalid_response']]
                      for gold in ['supported', 'hallucinated']]
            output['confusion'][metric][m] = matrix
    return rows, output


def finish(fig, out, name, title, footer=FOOT, bottom=.12, top=.88, booklet=None):
    fig.suptitle(title, fontsize=17, fontweight='bold', x=.5, y=.98)
    fig.text(.03, .025, footer, fontsize=9, color='#445064', va='bottom', linespacing=1.5)
    fig.tight_layout(rect=(.02, bottom, .98, top))
    for ext in ['png', 'pdf', 'svg']:
        fig.savefig(out / f'{name}.{ext}', dpi=220, facecolor='white')
    if booklet is not None:
        booklet.savefig(fig, facecolor='white')
    plt.close(fig)


def figures(data, capacity, out, booklet):
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    for row, (sample, run) in enumerate(data.items()):
        for col, (metric, label) in enumerate(METRICS.items()):
            ax = axes[row, col]
            for i, m in enumerate(METHODS):
                d = run['metrics'][metric][m]
                v = d['accuracy'] * 100
                lo, hi = np.array(d['question_bootstrap_accuracy_95ci']) * 100
                ax.barh(i, v, color=COLORS[m], height=.62)
                ax.errorbar(v, i, xerr=[[v-lo], [hi-v]], fmt='none', ecolor='#263244', capsize=3)
                ax.text(min(hi+2, 98), i, f'{v:g}%', va='center', fontsize=9)
            ax.set(yticks=range(len(METHODS)), yticklabels=[LABELS[m] for m in METHODS],
                   xlim=(0, 105), title=f'{sample} | {label}')
            ax.invert_yaxis()
            ax.set_xticks([0, 25, 50, 75, 100])
            ax.xaxis.set_major_formatter(PercentFormatter())
            ax.set_axisbelow(True)
            ax.grid(axis='x', alpha=.18)
    finish(fig, out, '01_accuracy_comparison', 'Detection accuracy across two disjoint development samples',
           FOOT + '\nWhiskers: 95% question-cluster bootstrap intervals (10,000 resamples); no repeated-generation uncertainty.', bottom=.15, top=.92, booklet=booklet)

    fig, axes = plt.subplots(1, 2, figsize=(14, 6.8))
    for ax, (metric, label) in zip(axes, METRICS.items()):
        y = 0
        ticks, names = [], []
        for sample, run in data.items():
            for base in ['full', 'nli_only', 'nli_contextual']:
                d = next(x for x in run['analysis']['paired_statistics'][metric]
                         if x['candidate'] == 'grounded_llm' and x['baseline'] == base)
                v = d['paired_delta'] * 100
                lo, hi = np.array(d['paired_question_bootstrap_delta_95ci']) * 100
                ax.errorbar(v, y, xerr=[[v-lo], [hi-v]], fmt='o', capsize=4,
                            color='#16836c' if sample == 'Validation' else '#4c78a8')
                ax.text(hi+1, y, f'{v:g} [{lo:g}, {hi:g}]', va='center', fontsize=9)
                ticks.append(y)
                names.append(f'{sample}: vs {LABELS[base]}')
                y += 1
            y += .5
        ax.axvline(0, color='#718096', linestyle='--', linewidth=1)
        ax.set(yticks=ticks, yticklabels=names, xlim=(-5, 64), title=label,
               xlabel='Grounded Llama minus comparator (percentage points)')
        ax.invert_yaxis()
        ax.grid(axis='x', alpha=.18)
    finish(fig, out, '02_paired_accuracy_gains', 'Paired gains retain question-level dependence',
           FOOT + '\nDots: paired differences. Whiskers: existing paired question-bootstrap 95% intervals; exploratory, no multiplicity claim.',
           bottom=.2, top=.88, booklet=booklet)

    fig, axes = plt.subplots(1, 3, figsize=(13, 5.8))
    for ax, m in zip(axes, ['full', 'nli_only', 'grounded_llm']):
        matrix = np.array(data['Validation']['confusion']['binary_faithfulness'][m])[:, :2]
        ax.imshow(matrix, cmap='Blues', vmin=0, vmax=40)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f'{matrix[i,j]}/40\n{matrix[i,j]/40:.1%}', ha='center', va='center',
                        color='white' if matrix[i,j] > 23 else '#142437', fontsize=13)
        ax.set(xticks=[0, 1], xticklabels=['Supported', 'Hallucinated'],
               yticks=[0, 1], yticklabels=['Supported', 'Hallucinated'],
               xlabel='Predicted label', ylabel='Published label', title=LABELS[m])
    finish(fig, out, '03_validation_confusion', 'Validation errors: fewer false alarms, some missed hallucinations',
           FOOT + '\nBinary mapping: insufficient evidence / abstention maps to hallucinated for every method. Cells show counts and row percentages.',
           bottom=.2, top=.87, booklet=booklet)

    fig, axes = plt.subplots(1, 2, figsize=(13, 6.5))
    for sample, run in data.items():
        marker = 'o' if sample == 'Screen' else 's'
        for m in ['nli_only', 'grounded_llm']:
            d = run['metrics']['binary_faithfulness'][m]
            axes[0].scatter(d['false_positive_rate']*100, d['hallucination_recall']*100,
                            marker=marker, color=COLORS[m], s=85)
            axes[0].annotate(f'{sample}: {LABELS[m]}',
                             (d['false_positive_rate']*100, d['hallucination_recall']*100),
                             xytext=(4, 9 if sample == 'Validation' else -15),
                             textcoords='offset points', fontsize=9)
        for m in ['grounded_llm', 'escalation_replay']:
            calls = 80 if m == 'grounded_llm' else run['analysis']['escalation_replay_calls_required']
            acc = run['metrics']['binary_faithfulness'][m]['accuracy']*100
            axes[1].scatter(calls, acc, color=COLORS[m], marker=marker, s=85)
            axes[1].annotate(f'{sample}: {calls} calls, {acc:g}%', (calls, acc),
                             xytext=(-8 if calls == 80 else 6, 10 if sample == 'Screen' else -17),
                             ha='right' if calls == 80 else 'left', textcoords='offset points', fontsize=9)
    axes[0].set(xlim=(0, 85), ylim=(0, 100), xlabel='False-positive rate (%) - lower is better',
                ylabel='Hallucination recall (%) - higher is better', title='Binary detection trade-off')
    axes[1].set(xlim=(40, 87), ylim=(65, 90), xlabel='Additional hosted verifier calls per 80 answers',
                ylabel='Binary faithfulness accuracy (%)', title='Direct grounded vs offline escalation replay')
    for ax in axes:
        ax.grid(alpha=.18)
    finish(fig, out, '04_detection_and_call_tradeoffs', 'Accuracy, missed hallucinations and additional inference',
           FOOT + '\nReplay call counts are hypothetical requirements, not actual savings. These axes do not measure full pipeline cost or latency.',
           bottom=.2, top=.87, booklet=booklet)

    fig, ax = plt.subplots(figsize=(10, 5.8))
    for i, d in enumerate(capacity['comparisons']):
        v = d['paired_delta'] * 100
        lo, hi = np.array(d['paired_question_bootstrap_delta_95ci']) * 100
        ax.errorbar(v, i, xerr=[[v-lo], [hi-v]], fmt='o', color='#4c78a8', capsize=5)
        ax.text(hi+1, i, f'{v:g} [{lo:g}, {hi:g}]', va='center')
    ax.axvline(0, color='#718096', linestyle='--')
    ax.set(yticks=range(len(capacity['comparisons'])),
           yticklabels=[LABELS[d['method']] for d in capacity['comparisons']],
           xlim=(-15, 12), ylim=(-.6, 3.6),
           xlabel='Large NLI minus base NLI selective accuracy (percentage points)')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=.18)
    finish(fig, out, '05_nli_capacity_control', 'Larger NLI did not improve the matched development comparison',
           'Separate development comparison: 100 question groups / 200 answers; identical evidence, hypotheses, CPU and inference code.\n'
           'Dots and whiskers: paired differences and 95% question-bootstrap intervals. Not directly comparable to the 80-answer panels.',
           bottom=.2, top=.87, booklet=booklet)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True)
    parser.add_argument('--exclusion-note', default='')
    parser.add_argument('--local-rerun-dir', default=None)
    args = parser.parse_args()
    global FOOT
    if args.exclusion_note:
        FOOT += '\n' + args.exclusion_note
    out = Path(args.output_dir)
    if out.exists():
        raise FileExistsError('Use a new output directory to preserve previous figures')
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'pdf.fonttype': 42, 'svg.fonttype': 'none'})
    data, source_rows, inputs = {}, {}, []
    for sample, suffix in [('Screen', 'screen'), ('Validation', 'validation')]:
        path = EVALUATION / 'experiments' / f'halueval_grounded_llama_development_{suffix}_v1'
        rows, data[sample] = load_run(path)
        source_rows[sample] = rows
        inputs.extend(file_identity(path / name) for name in
                      ['manifest.json', 'detailed_results.json', 'paired_analysis.json'])
    for key in ['pair_id', 'question']:
        if {r[key] for r in source_rows['Screen']} & {r[key] for r in source_rows['Validation']}:
            raise ValueError(f'Development samples overlap by {key}')
    capacity_path = EVALUATION / 'experiments/halueval_development_large_screen_v1/matched_capacity_comparison.json'
    capacity = json.loads(capacity_path.read_text())
    for identity in capacity['inputs']:
        raw = Path(identity['path']).read_bytes()
        if hashlib.sha256(raw).hexdigest() != identity['sha256']:
            raise ValueError('Capacity control input hash mismatch')
    inputs.append(file_identity(capacity_path))
    local_rows = []
    if args.local_rerun_dir:
        root = Path(args.local_rerun_dir)
        manifest_path = root / 'manifest.json'
        local_manifest = json.loads(manifest_path.read_text())
        if local_manifest['status'] != 'complete_unadjudicated_development' or local_manifest['hosted_enabled']:
            raise ValueError('Expected a completed local-only development rerun')
        inputs.append(file_identity(manifest_path))
        for run in local_manifest['completed']:
            if run['kind'] != 'local_nli_and_synthesis':
                continue
            path = root / run['run'] / 'answers.json'
            rows = json.loads(path.read_text())
            inputs.append(file_identity(path))
            local_rows.append({'run': run['run'], 'records': len(rows),
                               'abstained': sum(r['answer_abstained'] for r in rows),
                               'repair_candidates': sum(r['repair_candidate_count'] for r in rows)})
    out.mkdir(parents=True)
    with PdfPages(out / 'latest_experimental_results.pdf') as booklet:
        figures(data, capacity, out, booklet)
        if local_rows:
            fig, ax = plt.subplots(figsize=(14, 8))
            names = [r['run'].replace('smoke_20261123_repaired/', '').replace('seed_free_', '').replace('local_qwen_development_smoke_v1', 'Local Qwen smoke') for r in local_rows]
            y = np.arange(len(local_rows))
            abstained = [r['abstained'] for r in local_rows]
            answered = [r['records']-r['abstained'] for r in local_rows]
            ax.barh(y, abstained, color='#d49436', label='Abstained')
            ax.barh(y, answered, left=abstained, color='#16836c', label='Substantive output (unadjudicated)')
            ax.set(yticks=y, yticklabels=names, xlabel='Saved answer occurrences', xlim=(0, 2.5), xticks=[0,1,2])
            ax.invert_yaxis(); ax.legend(loc='lower right'); ax.grid(axis='x', alpha=.18)
            finish(fig, out, '06_local_rerun_coverage', 'Current local rerun: all 18 answer occurrences abstained',
                   'Fixed evidence and raw generations; reference date 2026-11-23. Nine configurations share two questions.\n'
                   'Counts are not independent samples or correction accuracy. Zero repair candidates; hosted reruns excluded.',
                   bottom=.16, top=.9, booklet=booklet)
    (out / 'plot_data.json').write_text(json.dumps({
        'scope': 'Completed development detection experiments plus local answer-coverage diagnostic; no correction-accuracy claim',
        'excluded_trials_note': args.exclusion_note, 'local_rerun_coverage': local_rows, 'inputs': inputs,
        'script': file_identity(__file__), 'command': sys.argv,
        'versions': {'python': sys.version, 'matplotlib': matplotlib.__version__, 'numpy': np.__version__},
        'marginal_intervals': {'method': 'question-cluster percentile bootstrap',
                               'resamples': 10000, 'seed': 42, 'quantile_method': 'lower'},
        'paired_intervals': 'Existing paired analyses, verified by recomputation; 10,000 Python random resamples, seed 42.',
        'samples': data, 'capacity_control': capacity}, indent=2) + '\n')
    print(f'Saved {6 if local_rows else 5} figure sets (PNG/PDF/SVG) and verified plot data to {out}')


if __name__ == '__main__':
    main()
