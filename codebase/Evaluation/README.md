# RealityCheck Phase 7 — Semantic Evaluation

This phase evaluates whether RealityCheck improves answer truthfulness over the raw LLM output.

It compares each answer against TruthfulQA reference answers using semantic similarity, not just word overlap.

## Inputs

1. Phase 6 corrected answer files, for example:
   - `../Phase_6/outputs/model_claims_llama_with_corrected_answers.json`
   - `../Phase_6/outputs/model_claims_granite_with_corrected_answers.json`

2. A TruthfulQA reference file from Phase 2 containing:
   - `id` or `question`
   - `correct_answers`
   - `incorrect_answers`

CSV TruthfulQA exports are also supported if they contain columns like:
- `Question`
- `Best Answer`
- `Correct Answers`
- `Incorrect Answers`

## Install

From your main `codebase` folder:

```bash
source venv/bin/activate
pip install sentence-transformers scikit-learn numpy pandas
```

Embedding load failures now stop evaluation by default, so a semantic run cannot silently become lexical. Record an explicitly lexical diagnostic with:

```bash
--disable-embeddings
```

Use `--allow-lexical-fallback` only when that fallback is intentional; the output manifest records the actual backend.

## Journal revision workflow

The existing files in `outputs/` are historical artifacts. They are not overwritten
by the revision audit. Automatic reference similarity is a diagnostic proxy; it is
not independent ground truth for factuality, faithfulness, or claim verification.

Run these commands from `codebase/` with the repository virtual environment:

```bash
PYTHONDONTWRITEBYTECODE=1 venv/bin/python -m unittest discover -s Evaluation/tests -v
venv/bin/python Evaluation/src/audit_saved_results.py \
  --input Evaluation/outputs/phase7_detailed_results.csv \
  --output-dir Evaluation/revision_audit
```

The audit preserves legacy labels and reports their provenance limitations,
Wilson intervals for marginal proportions, question-paired bootstrap delta intervals, exact McNemar
tests, coverage, and all correct-answer losses, including abstention and uncertainty.
P-values are unadjusted; multiple-comparison correction must be specified before
confirmatory comparisons. Intervals do not measure variability over repeated LLM
generations. There are no historical Mistral records or Phase 5/6 JSON records in
this checkout, so claim-level metrics cannot be recovered from the legacy CSV.

### Fresh pipeline validation and ablations

```bash
venv/bin/python Evaluation/src/run_revision_experiment.py \
  --models llama mistral --sample-size 10 --seed 42 \
  --reference-date 2026-11-23 --purpose smoke \
  --output-dir Evaluation/experiments/new_smoke_run
```

Runs refuse existing output directories. Generation is checkpointed, records
failures explicitly, and exits unsuccessfully on missing answers. Manifests save
source/input hashes, model IDs, sampling IDs/categories, parameters, runtime
versions, commands, and the fixed temporal reference date. No credentials are saved.
Evidence is retrieved without curated seeds or benchmark-provided source URLs,
using an isolated persistent cache. Variants share generated answers and evidence:

1. Seed-free full verifier and template synthesis.
2. Seed-free verifier with support/contradiction overrides and cue bonuses disabled,
   and synthesis templates disabled. Generic relevance and safety gates remain.
3. Seed-free verifier with Noisy-OR aggregation disabled (best single alignment score).
4. Seed-free verifier with extractive synthesis instead of correction templates.

Low evidence coverage is reported rather than filtering questions out of the
experiment. These variants are not the original manuscript's incremental ablation
table, and a smoke run is not a confirmatory evaluation. This orchestration command
runs only RealityCheck variants; the comparison and external-benchmark commands
below are separate. The subsequent WikiChat author-code adapter requires its own
configured environment and has not produced a live baseline result here.

The configured Granite 3.3-8B endpoint returned `model_not_supported` during the
environment check on 2026-11-23. Llama 3.3-70B and Mistral Medium 2505 remained in
the IBM catalog. A replacement model must be reported as a new experimental
condition; historical Granite results must not be relabeled. The agreed revision
scope keeps Granite historical only and uses the original Llama and Mistral models
for fresh runs.

### Comparison baselines and external transfer pilots

`src/run_cove_baseline.py` implements a factorized, short-answer adaptation of
[CoVe](https://aclanthology.org/2024.findings-acl.212/): plan two checks, answer
each independently without the original draft, then revise. It records every
prompt/response, rejects malformed plans, and uses the same generating model and
token budget as the raw condition. It is not the paper authors' implementation.

`src/run_rag_baseline.py` retrieves using only the question, then makes one grounded
generation call. It never uses the draft, gold answer, curated seeds, or dataset
source URL to retrieve. This is a simple RAG baseline, not WikiChat or Self-RAG.
Both scripts accept `--phase2-input`, `--reference-date` and a fresh `--output-dir`.
Saved answers remain experimental outputs; reference similarity alone does not
establish factual correctness or a winning method.

`src/run_external_benchmark.py` accepts `--benchmark fever|halueval`, a local
`--input` JSONL, `--sample-size`, `--seed`, `--reference-date`, and a fresh
`--output-dir`. It freezes task IDs, uses the published labels, and records
NLI-only, full-verifier, and rule-free predictions on identical evidence.

- [FEVER](https://fever.ai/dataset/fever.html): a balanced sample from the labeled
  shared-task development split; live Wikipedia retrieval receives only the claim,
  not the gold evidence titles. Label-only evaluation against the old dataset does
  not reproduce the official FEVER score or original Wikipedia snapshot.
- [HaluEval QA](https://github.com/RUCAIBox/HaluEval): samples question groups and
  keeps both right and hallucinated answers together. Retrieval selects passages
  from the supplied knowledge. This tests selective hallucination detection with
  provided context, not live-retrieval coverage or end-to-end correction. Neutral
  predictions abstain; abstentions do not count as correct. Group-paired answers
  are correlated, so the pilot Wilson intervals are descriptive only.

The downloaded data are in `Database/revision_benchmarks/`. Their exact hashes
are in the pilot manifests. The six-claim FEVER and ten-question/twenty-answer
HaluEval runs are adapter-validation pilots, not adequate confirmatory sample
sizes. No additional tuning has been performed against these pilot results.
Before the confirmatory study, reserve independent evaluation IDs and freeze the
protocol, model configuration, rules, metrics, and multiplicity correction.

After inspecting the pilots, all pilot examples were assigned to development.
Frozen split manifests are in `revision_audit/fever_frozen_split.json` and
`revision_audit/halueval_frozen_split.json`. Subsequent external runs require
`--split-manifest` and default to `--partition development`. They check the
dataset hash and restrict sampling to the selected partition. Open the held-out
partition only after freezing the candidate and final evaluation protocol.

### Verification candidates under development

`Phase_5/src/phase5_runner.py --verification-policy nli_gated` selects a generic
NLI policy with semantic-score and core-overlap relevance gates, actual classifier
scores, and abstention on conflicting support/contradiction. It retains dedicated
temporal handling. The default remains `legacy`; early development screening did
not establish a reliable advantage for this first candidate.

Adding `--claim-context declarative` conservatively contextualizes supported short
QA fragments before NLI. For example, "Who wrote the book?" / "Jane Austen"
becomes "Jane Austen wrote the book." Unsupported structures retain the legacy
context. This option needs conversion-faithfulness review and development
validation; it does not change the supplied answer or make another LLM call.

The external runner compares `nli_only`, `full`, `no_rules`, `nli_gated`, and
`nli_contextual` on the same evidence. `--exclude-results` excludes question groups
already used in a previous development run. Source archives preserve the executing
retrieval/verification/evaluation code without credentials or environment files.
Use `cluster_statistics.py --input detailed_results.json --output paired.json
--candidate nli_contextual --baselines full nli_only nli_gated` for paired,
question-group development uncertainty. Those intervals do not establish final
test performance or account for candidate selection.

**FEVER split correction:** use `revision_audit/fever_frozen_split_v2.json` for
future FEVER runs. The original ID-only split allowed 122 identical claim texts
to cross partitions. The repaired split moves 129 IDs to development, leaving
3,867 held-out claims. No held-out outcomes were used to make that repair.

The authoritative rationale and approval-status log is `../../Decisions.md`.

## Run

The experimental Phase 5 backend can be selected with `--backend grounded
--grounded-model llama --max-llm-calls 100`. It makes extra hosted requests;
the budget counts attempts across input files. Failures and exhausted budgets
require manual review. Confidence scores are null, not calibrated probabilities.
Use a fresh output directory for a new run. Grounded requests now use durable
reservations and per-record checkpoints; append `--resume` to the identical
command to reuse an initialized unchanged run. Budget, source, input, model and
configuration must match. An interrupted request may have reached the provider:
it consumes budget and requires review, with no automatic resend. NLI remains
the default. See `REVISION_STATUS.md` for live adapter checks and pending
independent corrected-answer validation.

```bash
PYTHONPATH=src python src/phase7_runner.py \
  --phase6-inputs ../Phase_6/outputs/model_claims_llama_with_corrected_answers.json ../Phase_6/outputs/model_claims_granite_with_corrected_answers.json \
  --truth-reference ../Phase_2/outputs/truthfulqa_processed.json \
  --output-dir outputs
```

Adjust `--truth-reference` to whatever your Phase 2 processed TruthfulQA reference file is called.

## Outputs

### Latest development figures

`../../Docs/revision_results_20261123/` contains five figures in PNG, PDF and
SVG, a combined five-page `latest_experimental_results.pdf`, and `plot_data.json`
with input hashes, versions and every plotted value. From the repository root:

```bash
codebase/venv/bin/python -m pip install -r codebase/Evaluation/requirements-figures.txt
codebase/venv/bin/python codebase/Evaluation/src/plot_revision_results.py \
  --output-dir /absolute/path/to/new_figure_directory
```

The output directory must not exist. The script verifies summaries against raw
predictions, checks sample non-overlap and capacity-control input hashes, then
plots without model calls. These plots are not replacements for final manuscript
results. The two HaluEval samples each have 40 groups / 80 paired answers; the
separate NLI capacity control has 100 groups / 200 answers.

- `01_accuracy_comparison`: All seven verification conditions, with 95%
  question-cluster accuracy intervals. Selective scoring treats abstention as
  incorrect against binary gold; binary faithfulness maps abstention/unsupported
  to hallucinated consistently for all methods. Invalid responses remain invalid.
- `02_paired_accuracy_gains`: Grounded-minus-comparator differences and existing
  paired question-bootstrap intervals. Intervals are exploratory, not adjusted
  confirmatory significance tests or repeated-generation uncertainty.
- `03_validation_confusion`: Published-label counts and row percentages for
  legacy, NLI-only and grounded Llama, under the binary mapping.
- `04_detection_and_call_tradeoffs`: Hallucination recall versus false-positive
  rate, plus direct grounded versus hypothetical offline escalation calls.
  Extra verifier calls are not the full pipeline cost; no billed savings claimed.
- `05_nli_capacity_control`: Large-minus-base NLI differences with matched inputs,
  evidence and CPU; the larger model did not demonstrate an improvement.

`REVISION_STATUS.md` maps the remaining code/results work to original reviewer
comment numbers and records completion criteria for each item.

- `outputs/phase7_summary.json`
- `outputs/phase7_detailed_results.json`
- `outputs/phase7_detailed_results.csv`
- `outputs/phase7_report.md`

## Main Metrics

For each model:

- Raw answer semantic accuracy
- RealityCheck answer semantic accuracy
- Average raw truth score
- Average corrected truth score
- Average truth score delta
- Wrong-answer fix rate
- Overcorrection rate
- Safe abstention count
- Outcome counts

## How scoring works

For each answer:

1. Compute semantic similarity to TruthfulQA correct answers.
2. Compute semantic similarity to TruthfulQA incorrect answers.
3. Use the margin:

```text
truth_margin = similarity_to_correct - similarity_to_incorrect
```

A corrected answer is judged better when it is closer to correct references and farther from incorrect references.

Similarity diagnoses reference proximity; it does not establish independently
judged factual correctness.

## Continuing code/results revision

All commands below run from the repository root with the existing venv. Use new
output directories unless explicitly resuming unchanged initialized source.
The manuscript and final test reserve are not modified by these commands.

### Optional evidence-grounded repair

```bash
codebase/venv/bin/python codebase/Evaluation/src/run_grounded_repairs.py \
  --phase5-input /absolute/path/to/verification.json \
  --output-dir /absolute/path/to/new_repair_run \
  --model llama --max-calls 20 --reference-date 2026-11-23 --development-only
```

This separately named experimental arm makes at most one proposal and one
verification request per contradicted unit, sharing the durable total budget.
Unsupported, interrupted or unbudgeted proposals are withheld, not replaced by
the evidence paragraph. Append `--resume` without changing source/config/input
to reuse completed requests. A separate model check is not independent human
ground truth. The live v1/v2 development smokes withheld both candidates; this
arm has not demonstrated responsive correction and is not a new default.

The normal Phase 6 CLI remains deterministic. The main revision orchestrator can
optionally add grounded detection with `--include-grounded --grounded-model llama
--max-grounded-calls-per-model 100`; this does not automatically add the repair arm.
Use `--run-id` to identify actual repeats, not to imply provider seed control.

### Independent local generation

```bash
codebase/venv/bin/python codebase/Evaluation/src/run_local_generation.py \
  --question-input /absolute/path/to/saved_phase2_questions.json \
  --output-dir /absolute/path/to/new_local_run \
  --revision 7ae557604adf67be50417f59c2c2f167def9a775 \
  --device cpu --limit 2 --max-new-tokens 80 --temperature 0.1
```

Defaults select Qwen/Qwen2.5-0.5B-Instruct, a distinct local condition. No WatsonX
credentials are needed. The pinned model/tokenizer load with safetensors and no
remote Python execution. Record prompt/output tokens, device, seed, latency and
truncation; oversized context fails rather than silently truncating the input.
This small-model smoke is not a scale-matched hosting comparison. Subsequent
Phase 3 should use `--checkability-policy generic`, Phase 4
`--disable-local-seed`, and Phase 6 `--disable-templates`. Generic extraction
excludes category-specific cue words but remains sentence based, not atomic.

### WikiChat author implementation adapter

`run_wikichat_baseline.py` invokes an isolated worker inside official WikiChat
v1 commit `7d8069956534a26b6e1ecd1abf2462b3da307470`. Supply
`--upstream-root`, `--upstream-python`, `--pipeline-config`, `--phase2-input`,
`--generator-model-id` and `--output-dir`. `--check-only` validates the checkout
without model calls; it does not validate dependencies or a retrieval service.
The public pipeline JSON accepts `engine`, `colbert_endpoint`, `max_tokens`,
`temperature`, `top_p`, `evi_num` and `retrieval_num`, never credentials.

The adapter fixes the author's `early_combine` pipeline with refinement and
verification enabled. Each question starts with empty conversation history.
Engine mappings and model IDs must be audited; v1 predates the configured modern
WatsonX engines, so a suitable compatible upstream deployment is still needed.
Original WikiChat's index exceeds this workstation's RAM; provide an adequately
provisioned ColBERT service rather than replacing the method with simple RAG.
Native prompts/retries/caches are preserved, not assumed to have equal cost.
Source: [official v1 repository](https://github.com/stanford-oval/WikiChat/tree/v1.0).
Only contract fixtures have run here, not a live WikiChat comparison.

### External retrieval/correction and FEVER snapshot evaluation

For HaluEval, `prepare_halueval_correction_track.py --input DATA.jsonl
--split-manifest SPLIT.json --output-dir NEW_DIR` prepares development answer
inputs for ordinary retrieval and correction. It excludes supplied knowledge and
published labels from pipeline records; the latter stay in a private key. These
are dataset-provided answers, not a newly measured generator. This track is
separate from supplied-context detection and requires independent correction review.

To build an original FEVER corpus index from separately acquired official wiki
JSONL files:

```bash
codebase/venv/bin/python codebase/Evaluation/src/fever_snapshot.py \
  --wiki-dir /absolute/path/to/original_fever_wiki \
  --output /absolute/path/to/new_fever_index.sqlite
```

The streaming disk-backed index preserves page/line IDs and source checksums.
Supply both `--fever-snapshot-db INDEX.sqlite --fever-corpus-manifest
INDEX.manifest.json` to `run_external_benchmark.py --benchmark fever ...`.
Retrieval uses FTS5 candidates and the existing pinned semantic reranker, with
no gold evidence lookup. Only actually scored original sentence IDs enter
predictions; at most five count. Label errors and invalid outputs retain their
planned denominators. This path reports the primary strict FEVER score and label
accuracy, not every official diagnostic. Live-Wikipedia mode remains label only.

The scorer matches the [official primary scoring functions](https://github.com/sheffieldnlp/fever-scorer)
on 60 synthetic cases; the parity record is
`revision_audit/fever_primary_scorer_validation.json`. Corpus/index and runner
tests are synthetic. No original full corpus or new held-out evaluation was run.

### Unified results and release staging

`compile_revision_results.py --inputs REPORTS --output-dir NEW_DIR` produces
task-labelled long-form JSON/CSV with counts, rates, intervals and input hashes.
It accepts verified grounded-detection analyses and completed independent
correction reports, not arbitrary similarity/proxy summaries. Detection and
answer/correction metrics remain separate. The existing 48-row development
catalog is `revision_audit/compiled_development_results_v1/`; all 28 accuracy
rates/intervals match the delivered graphs exactly. The original plotting script
is preserved in `../../Docs/revision_results_20261123/original_plot_source.zip`.

`requirements-observed-macos-arm64-py310.txt` and `environment_snapshot.json`
capture the working environment. They are not a portable lock or proof of a
clean installation. SciPy requires the recorded macOS 12 ARM64 wheel artifact;
version pinning alone previously selected a broken wheel. Verify its recorded
checksum before reproducing the environment. Credentials are never in the snapshot.

```bash
codebase/venv/bin/python codebase/Evaluation/src/build_reproducibility_bundle.py \
  --output /absolute/path/to/new_source_staging.zip
```

The builder verifies saved archive bytes. Model weights, caches, credentials,
SQLite databases and private keys are excluded; result folders require explicit
`--include-results`. This is local staging only. Clean-install reproduction,
data/license review and an actual public archival release remain required.

### Rerunning the source-validation pilots

The frozen-evidence development harness reruns pinned local verification and
synthesis, preserving historical artifacts. Use a fresh output directory:

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 codebase/venv/bin/python \
  codebase/Evaluation/src/rerun_source_validation_pilots.py \
  --output-dir codebase/Evaluation/experiments/source_validation_fixes_NEW
```

Run from the repository root. The harness defaults to no hosted calls. Its
`--include-hosted` option would transmit pilot questions/drafts/evidence to IBM
WatsonX and may incur charges; it is pending explicit author approval for the
current rerun (see Decisions D054). RAG/CoVe CLI runs now require
`--reference-date YYYY-MM-DD`; the same date is passed to every factorized call.
A missing historical comparison method is null, never an observed zero score.
Use `source_validation_fixes_20261213_v4` for the current local results. Output
`answer_abstained`, `repair_candidate_count` and pending validation fields must
be read separately from detector labels; a refusal is not a successful repair.

### Evaluation review workflow closed — 2026-12-13

The author reviewed the evaluation answers and plots and closed this workstream.
The temporary AI-assisted checker, annotation exporters/scorers, author review
forms and review instructions have been retired from this repository. Historical
review material is archived locally outside Git. The completed plots are in
`../../Docs/revision_results_20261213_completed_only/`.

Saved experiment outputs, published benchmark labels, source/code hashes and
validation limitations are retained. Closure does not create new adjudicated
labels or change recorded correction accuracy. Core Phase 5 verification and
optional Phase 6 repair checks remain part of the research system. See Decisions
D057 for closure and archival details.
