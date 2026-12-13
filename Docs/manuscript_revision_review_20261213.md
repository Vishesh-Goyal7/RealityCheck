# RealityCheck PLOS manuscript: reviewer-to-revision checklist

Reviewed 13 December 2026. Manuscript: `RealityCheck_PLOS_Converted/RLC_PLOS.tex`.
Reviewer source: `RealityCheck Comments.pdf`, 11 pages. This is a review and revision
plan; the manuscript, bibliography, figures and experimental results were not edited.
The evaluation workstream remains closed. Skipped/incomplete hosted trials are not
used as successful experiments or plotted results.

## Main assessment

The PLOS conversion changes presentation but retains the original scientific claims
and tables. Those claims cannot simply be carried forward. The strongest completed
result is **supplied-context factual-consistency detection on HaluEval development
samples**, with a separately evaluated hosted verifier. It is not a demonstration
of improved end-to-end answer correction, universal model independence, or safe
high-stakes deployment. Rebuild the abstract, contributions, methods, results and
conclusion around that distinction.

Suggested title direction: **RealityCheck: An Evidence-Grounded Framework for
Factual Verification of Language-Model Responses**. Describe conservative answer
synthesis as a system component whose correction effectiveness remains limited.
Do not present a title change as satisfying missing empirical requirements.

## Evidence that can actually be reported

Values below come from `Docs/revision_results_20261213_completed_only/plot_data.json`;
its input hashes were checked. Each of the two disjoint HaluEval samples has
40 question groups and 80 paired answers. The sample called “Validation” in the
artifacts is a development sample, not an untouched confirmatory test set.

| Task/sample | Legacy detector | Grounded Llama verifier | Correct interpretation |
|---|---:|---:|---|
| HaluEval screen, binary mapping | 42/80 = 52.50% [43.75, 61.25] | 65/80 = 81.25% [72.50, 88.75] | Agreement with published labels after mapping non-support/abstention to hallucinated |
| HaluEval development validation, binary mapping | 46/80 = 57.50% [47.50, 67.50] | 64/80 = 80.00% [72.50, 87.50] | Detection/faithfulness proxy against supplied knowledge, not answer correctness |
| HaluEval screen, abstention-penalized label agreement | 31/80 = 38.75% [30.00, 47.50] | 56/80 = 70.00% [61.25, 78.75] | Stored metric name `selective`; denominator remains all 80 answers |
| HaluEval development validation, same label-agreement metric | 29/80 = 36.25% [28.75, 43.75] | 57/80 = 71.25% [62.50, 80.00] | Not conditional accuracy restricted to answered cases |

Brackets are 95% question-cluster bootstrap intervals, conditional on the saved
outputs. Binary paired differences are +28.75 percentage points [17.50, 40.00]
for screen and +22.50 [11.25, 32.50] for development validation. Do not pool the
samples with other development screens or treat paired answers as independent.

Other reportable completed evidence:

- Final frozen-evidence local rerun v4: nine configurations, 18 answer occurrences
  on two shared questions; all 18 abstained, zero repair candidates. These are
  repeated configurations, not 18 independent questions. Four additional outputs
  are synthesis-only replays of saved grounded verdicts, not fresh verification.
- Small transfer pilots: six FEVER claims and ten HaluEval question pairs/twenty
  answers. The local rerun's legacy/full label agreement is 2/6 and 9/20;
  NLI-only is 2/6 and 12/20. Gated/contextual agreement is 3/6 and 10/20; those
  methods lack historical comparison counts, so do not claim a before/after gain.
- Matched NLI-capacity development comparison: 100 question groups/200 answers.
  Larger NLI did not improve the observed estimates; paired intervals include
  zero. This does not establish that model capacity never helps.
- Local `Qwen/Qwen2.5-0.5B-Instruct` pipeline smoke: two questions. It demonstrates
  that local generation can feed the pipeline, not cross-model performance
  equivalence or a hosting-effect comparison.
- Historical Llama/Granite CSV audit: 100 saved pairs per model; lexical reference
  proxy rates were Llama 55% to 22%, Granite 60% to 31%. These are adverse proxy
  diagnostics, not human factual-accuracy measurements. Historical Mistral/claim
  metrics cannot be reconstructed from that CSV. Do not hide these diagnostics
  while retaining the historical improvement narrative.
- CoVe/simple-RAG pilots exist, but do not establish matched, validated correction
  superiority. WikiChat has an adapter/contract tests, not a completed live result.
- Offline escalation replay is retrospective: 49/80 or 51/80 hypothetical
  verifier requests, not an executed cascade or measured savings on requests
  already made. The direct grounded screens each actually used 80 calls.

Author review closes the workflow; it does not create missing independent
claim/replacement labels, inter-rater agreement, repeated-generation variance,
held-out results or a new correction-success estimate. No retired review tool
needs to be reintroduced to state these evidence limits accurately.

## Required manuscript changes, in editing order

### 1. Rewrite the title, abstract, introduction and contributions

**Locations:** title line 215; abstract line 235; introduction lines 260–279;
conclusion lines 673–687. **Reviewers:** R1.3, R1.5, R1.9–11; R2.1–2, R2.8.

- Define the target as factual claims in short QA responses. Distinguish world
  factuality from faithfulness to supplied evidence and from unsupported content.
  A context-supported statement can be outdated or wrong in the world.
- Replace “no such widely used mechanism,” general novelty/superiority claims,
  universal “model agnostic,” and high-stakes readiness with scoped claims.
- Replace the three-model correction-success narrative with the completed task,
  actual sample sizes and main detection results above, alongside limitations.
- Remove claims that every component necessarily improves accuracy, deterministic
  synthesis prevents secondary hallucinations, or low overcorrection is established.
- Shorten the abstract: approximately 317 whitespace-delimited words in the source,
  above the PLOS 300-word limit. Recount the final rendered/exported abstract.
- Make contributions concrete: modular implementation; explicit verification
  variants; development comparisons with uncertainty; conservative withholding
  and reproducible artifacts. Avoid claiming empirical results for untested arms.

### 2. Replace the six-metric evaluation story with task-specific definitions

**Locations:** lines 385–460, especially equations in Evaluation Metrics.
**Reviewers:** R1.3, R1.5–6; R2.2, R2.5–6.

- Delete the assertion at line 387 that TruthfulQA answer references provide
  generated-claim labels without additional annotation. References support a
  similarity diagnostic; they do not label arbitrary extracted/replacement claims.
- Specify label sources and denominators for each task. Report detector label
  agreement, hallucinated-class recall/precision and false-positive rate with
  explicit positive class, abstention policy and counts. Distinguish FEVER
  Supported/Refuted/NotEnoughInfo from HaluEval's paired answer labels.
- Explain both HaluEval mappings. Rename the stored `selective` metric in prose
  or define it carefully: abstentions count as errors over all examples; it is
  not accuracy conditional on accepting an answer.
- Remove numerical claim accuracy, correction success and damaging overcorrection
  unless independently justified labels actually exist. If their definitions are
  retained for future work, mark them unmeasured in this study. Pipeline verdicts
  and action/status labels cannot serve as the truth labels for their own accuracy.
- Separate harmful wrong replacements, omission/loss of useful content, abstention,
  factuality, faithfulness, responsiveness and completeness. Zero output is not
  a successful correction or proof of safe performance.
- Describe benchmark label/entity/temporal ambiguities without silently editing
  labels. Supplied-context consistency is not independent truth verification.

### 3. Add an experiment inventory, sampling protocol and model table

**Locations:** Dataset/Generation lines 321–331, models lines 389–393,
configuration lines 395–405, environment line 462. **Reviewers:** R1.3, R1.5–6,
R1.9; R2.3, R2.6, R2.9.

- Correct “stratified random sample” to the implemented sampling procedure for
  each run; record seed, exact group count, answer count, selected IDs, source
  hashes, whether raw outputs/evidence were shared, and overlap/exclusion rules.
  817 is TruthfulQA's corpus size, not the number tested by this revision.
- Separate historical CSV audit, two-question pipeline smokes, supplied-context
  HaluEval detection, six-claim FEVER pilot, capacity comparison and baselines.
  A benchmark count alone must not imply comparable end-to-end evaluations.
- Identify generator versus verifier. The grounded HaluEval score belongs to
  a verifier judging benchmark answers; it is not raw Llama generation accuracy.
- Give exact IDs: `meta-llama/llama-3-3-70b-instruct`,
  `mistralai/mistral-medium-2505`, local Qwen ID above, pinned model revisions,
  and the historical Granite identity as supported by its original manifest.
  Keep Granite historical; do not imply a fresh Granite reproduction.
- Provide per-run prompts, temperatures, token limits, seeds, CPU/device and
  package versions from manifests. Hosted verifier temperature 0 is not a proof
  of deterministic inference. Local Qwen uses different size/training/settings;
  do not claim controlled generator parity across those deployments.
- Give the fixed experiment reference date 2026-11-23 and distinguish it from
  later source-check/access dates. Explain which historical prompts lacked a
  date and that the proposed fresh date-conditioned hosted trials were excluded.

### 4. Resolve contamination claims explicitly

**Locations:** retrieval lines 339–343, configuration line 399, rules line 356.
**Reviewers:** R1.3; R2.3.

- Describe the curated seed bank/category rules as historical design choices,
  documenting their origin where known; do not assert a pre-evaluation creation
  date without evidence. Disclose benchmark-linked Wikipedia source URLs as
  another potential advantage in the legacy path.
- Describe seed-free/source-hint-free retrieval and generic checkability options
  actually used in revised smokes. Separate disabled rules, disabled templates,
  disabled aggregation, gated NLI, contextual NLI and supplied-context detection.
- Explain the remaining scope guard/temporal arithmetic and their conservative
  behavior; do not call all legacy category rules high precision without data.
- Supplied HaluEval knowledge bypasses open retrieval: it cannot demonstrate that
  real-world retrieval contamination or evidence coverage has been solved.

### 5. Make methodology and diagrams match the implemented versions

**Locations:** Fig 1, claim extraction line 333, verification lines 345–359,
synthesis lines 361–371. **Reviewers:** R1.2, R1.8; R2.3–4, R2.6, R2.9.

- Use one actual six-phase sequence: preprocessing, generation, sentence/claim
  extraction, retrieval, verification, synthesis. Current Fig 1 starts with
  generation, omits preprocessing and splits verification into two stages;
  its numbering disagrees with the text. Explain that ablation rows are
  configurations, not a one-row-per-phase enumeration.
- Extraction is rule-based sentence segmentation/checkability, not transformer
  atomic decomposition. Correct the introduction and Fig 1. Compound units and
  extraction omissions limit “claim-level” interpretations.
- Specify retrieval/page/chunk limits, overlap, filtering thresholds, normalized
  dot-product ranking, NLI revision/label mapping, margins and aggregation. Add
  a configuration table keyed to each frozen experiment, not one invented global
  setting. Noisy-OR over overlapping chunks is a heuristic, not calibrated belief.
- Separate legacy multi-signal NLI, gated/contextual NLI and hosted grounded
  verification. Current wording implies one universal backend. Include the
  `needs_manual_review` outcome and temporal year ambiguity/entity-binding rules.
- Provide synthesis pseudocode and an action table: keep supported text subject
  to question/date alignment; omit insufficient text; withhold unverifiable
  repairs; preserve non-checkable units with their status; deterministic age
  arithmetic only when its evidence prerequisites hold; deduplicate/join.
- Remove the claim that an arbitrary evidence paragraph is a corrected answer.
  Remove unsupported descriptions of universal hedging/confidence tuning and
  guaranteed grammatical coherence. Current generic fallback withholds it.
- Describe optional hosted propose-and-check repair separately: it makes extra
  model calls, can fail/withhold, and is not independently validated by its own
  checker. Deterministic control flow, temperature zero and factual correctness
  are three different properties.
- Formalize answer abstention and repair-candidate status; historical six-status
  prose does not capture current behavior. Do not equate “fully supported”
  detector status with independent correctness/responsiveness.

### 6. Rebuild all quantitative tables and the Results narrative

**Locations:** Tables 1–5 and lines 466–631. **Reviewers:** R1.5–7, R1.11;
R2.5–6.

| Existing item | Required disposition |
|---|---|
| Table 1: three-model claim/answer accuracy, recall, correction and overcorrection | Replace with task-specific verified detection tables and a separate experiment inventory. Original 63→87%, 55→85%, 78% correction, 5–7% overcorrection etc. lack the required evidentiary basis. Do not relabel the new detector score as old correction accuracy. |
| Table 2: 43/52/48% supported and other verdict proportions | Remove unless exact source records/counts reproduce them. Any new distribution is model-predicted labels, not true hallucination prevalence. |
| Table 3: 45/27/16/3/5/4% synthesis categories | Replace with actual run-specific action/abstention counts. Do not repair the 72%/91% discrepancy merely by changing the sum: categories do not establish successful correction. |
| Table 4: five pages, ten chunks, 94% coverage, 65% cache hits | Remove unsupported values or regenerate from the exact relevant run logs. Separate candidate pages, retained pages, scored chunks, raw retrieval coverage and usable evidence coverage. State pooling weights/counts. |
| Table 5: 60→65→72→78→84% incremental ablation | Replace with implemented matched variants on shared inputs, with intervals; present inconclusive/adverse results. Do not preserve the invented monotonic contribution narrative. |

Report the local abstention result explicitly in a separate diagnostic, not as
18 independently evaluated topics. Describe the capacity comparison as a negative
result. Historical proxy degradation belongs in an audit/supplementary diagnostic
if historical results are discussed. Do not mix lexical and embedding similarity
rescoring versions or report either as independently verified correctness.

### 7. Report appropriate uncertainty and resource accounting

**Locations:** add Statistical Analysis in Methods and uncertainty columns/captions.
**Reviewers:** R1.6–7; R2.5–6.

- Preserve question pairs/clusters for bootstrap intervals and paired differences;
  give 10,000 resamples, seeds and estimator conventions as recorded in artifacts.
- Do not use example-level independent tests on paired HaluEval answers or count
  repeated configurations as replications. The observed uncertainty is conditional
  on saved generations, not stochastic-generation variability.
- Avoid “significant across all models.” The current displayed paired intervals
  are development estimates; a preregistered/held-out comparison family and
  repeated-generation SD are not present. If reporting existing p-values, identify
  the metric/proxy, test, family and adjustment status precisely. Do not fabricate
  new significance claims from an interval or tooling capability.
- Give actual hosted requests/tokens and local inference/retrieval timing only
  where recorded. Distinguish cache/replay runs from live operation and missing
  telemetry from zero. The best detector uses extra hosted calls; blanket token
  savings and no-additional-LLM-calls claims must be removed or scoped to the
  deterministic synthesis branch. Replay savings are hypothetical.

### 8. Present baselines and external evaluation without overstating completion

**Locations:** new baseline/benchmark Results subsections. **Reviewers:** R1.3–4;
R2.2, R2.7–8.

- Add factual comparison of raw responses, simple question-only RAG, factorized
  short-answer CoVe adaptation and the verifier variants where completed data
  exist; explain different tasks and call budgets. A verifier comparison is not
  a substitute for a correction-pipeline baseline.
- Identify simple RAG and CoVe as project adaptations, not official WikiChat or
  Self-RAG. Do not equate internal NLI ablations with the two requested external
  mitigation baselines.
- State honestly that live WikiChat comparison is absent; an adapter/contract
  test is not an experiment. GPT/Claude comparison is a reviewer suggestion,
  not a completed result. Discuss scope without implying it was tested.
- FEVER live-Wikipedia labels are not official FEVER evidence-set/snapshot scores.
  A scorer fixture or validated corpus loader is not a completed official run.
- Two additional dataset names now exist, but the six-claim FEVER pilot and
  supplied-context HaluEval detection do not fully meet R1's request for robust
  correction evaluation on at least two additional benchmarks. List this as
  partially addressed, not resolved by prose. FActScore was not evaluated.

### 9. Replace illustrative success stories with traceable cases and add ethics

**Locations:** case studies lines 633–660; limitations lines 662–671; new ethics
subsection before Conclusion. **Reviewers:** R1.8, R1.10–11, minor ethics;
R2.1–2, R2.8.

- Identify every case by run/question/claim ID, raw output, actual evidence URL,
  fixed date, action and final output. The currency/retention/swimming examples
  cannot be called representative experimental successes without source traces;
  if retained as template illustrations, label them illustrative and disclose
  their template origin.
- Include failure/withholding cases, stale ages, compound statements, scope
  overreach and irrelevant evidence. Distinguish insufficient French grade from
  failing an overall exam or the mathematics myth if Einstein is discussed.
- Explain source bias, coverage gaps, temporal drift, benchmark-label ambiguity,
  evidence-as-data handling, retained unsupported/non-checkable content, and the
  risk of omissions as well as wrong rewrites. No acceptable clinical/legal error
  threshold was estimated here; do not invent one or claim deployment safety.
- Address user visibility of modifications/evidence/abstention, automation bias
  and dual use. Do not claim a user study or independent multi-reviewer protocol
  because the author reviewed the outputs; no such new experiment was recorded.

### 10. Expand and correct related work and bibliography

**Locations:** Related Work lines 281–319 and `sn-bibliography.bib`.
**Reviewers:** R1.10, minor references; R2.1, R2.7–9; editorial item 5.

- The bibliography still has 11 records. Add relevant coverage of corrective/
  adaptive retrieval, self-verification, uncertainty and factuality evaluation:
  Self-RAG, CRAG, FLARE, retrieval-and-revision, SelfCheckGPT, semantic entropy,
  WikiChat, CoVe, FActScore, FEVER and HaluEval, plus appropriate taxonomy and
  evidence-grounded verification work. R1 requested 30+ references; assess
  relevance rather than padding the bibliography.
- Correct the citation of Farquhar's semantic-entropy paper as support for an
  NLI verifier (e.g. lines 266/302). Verify every bibliographic record against
  original proceedings/publisher pages before adding it to the manuscript.
- Compare what each method detects/corrects, required evidence/model access,
  extra calls and evaluated tasks. Remove unsupported dismissal of other systems
  and “first/no existing mechanism” claims. The current custom `citet` wrappers
  also risk duplicated author names; use consistent numbered citations.

### 11. Finish PLOS formatting and submission elements

**Locations:** preamble, abstract/title page, figures, end matter.
**Reviewers:** R1.1/minor; R2.9; editorial items 1, 3–5.

- PLOS template/BST conversion is present. The body no longer contains a Lorem
  ipsum Author Summary; remaining LOREM/IPSUM macro definitions are unused.
  Do not reintroduce an Author Summary solely to answer an obsolete placeholder
  complaint; the bundled template explicitly omits it for PLOS ONE.
- Correct actual current source defects: duplicated `fig:verification` label,
  undefined `fig:verification_distribution`, and the verification-flow image
  repeated where the verdict distribution was intended. The distribution image
  exists but is not correctly connected. Replace its unsupported old data.
- Bundled figures exist, so “placeholders only” is no longer literally true.
  Nevertheless Fig 1/3 are methodologically outdated and Fig 4/5 repeat unsupported
  original numbers. Rebuild diagrams and select completed-only result figures.
  Prefer source vector files where available; inspect legibility at final size.
- Set the final submission switch to `plosshowfiguresfalse`; retain captions and
  upload separate figures. Add Supporting Information captions after references
  and use the correct upload category/file numbering. Keep a separate illustrated
  local review build if useful. Split dense tables and avoid spurious zero bars
  for metrics that are unmeasured/not applicable.
- Add a complete Data/Code Availability statement: the converted source currently
  has no statement, rather than the former contradictory Kaggle/template text.
  Ensure funding, competing interests and contributor declarations are complete
  in the appropriate manuscript/submission fields; do not invent their contents.
- Proofread throughout: “don't thing,” “can hard,” “Out proposed,” “1ayer,”
  “improvised,” “evidences,” repeated words and incorrect section-number prose.
  Unnumbered-heading wrappers conflict with references to Section II/III/4.4.
- Recompile after edits; check every page, bibliography/cross-references, tables,
  captions and supporting files. `pdflatex` was not available in this environment,
  so removal of the previously reported corrupt page 9 is not certified by a new
  manuscript PDF render in this review.

Current policy references checked 13 December 2026:
[PLOS LaTeX instructions](https://journals.plos.org/plosone/s/latex),
[PLOS submission guidelines](https://journals.plos.org/plosone/s/submission-guidelines),
[PLOS code sharing](https://journals.plos.org/plosone/s/materials-and-software-sharing).
The first requires numbered Vancouver references and separate figure uploads;
the second specifies the 300-word abstract limit and end-of-manuscript supporting
captions. Check final submission details against these pages when packaging.

### 12. Make the availability and reproducibility claims accurate

**Locations:** new availability statement, Methods configuration table, supplement.
**Reviewers:** editorial 2; R1.2, R1.7; R2.9.

- The public repository now exists and contains newer plotting/result files;
  this is genuine progress over the submitted manuscript. Remote main observed
  in this review: `9557057166877dbb1e4b777b1cba11791b8b3732`. Do not repeat the
  earlier claim that none of these files is public.
- Verify the exact paper release includes code, configs, prompts, raw/derived
  predictions, per-item denominators, plotting data, run manifests/source hashes,
  versioned dependencies and acquisition instructions for third-party datasets.
  Current presence in a GitHub tree is not a certified clean-environment rebuild.
- Check licensing/redistribution, specify access restrictions for hosted models,
  give a stable commit/tag and create/cite an archival DOI only if actually
  deposited. No license file appeared in the inspected tree; do not invent a
  license, Zenodo DOI, public evidence archive or an unrestricted model endpoint.
- Temporary review forms/checkers were retired at the author's request. They
  need not become a publication claim. Preserve enough underlying result data
  and provenance to reproduce every number that remains in the article.

## Coverage of every substantive reviewer request

| Reviewer item | Disposition based on the completed work | Checklist sections |
|---|---|---|
| R1.1 placeholders/clean manuscript | Partly addressed by conversion; rendering, proofreading and availability still required | 1, 11 |
| R1.2 code/pseudocode/configuration | Public code progress; formal method specification and release verification remain | 3, 5, 12 |
| R1.3 benchmarks/contamination | Seed-free variants and extra detection datasets exist; robust correction/generalization requirement only partial | 2–4, 8 |
| R1.4 strong baselines | RAG/CoVe pilots partial; no live WikiChat and no validated superiority | 8 |
| R1.5 metrics/ground truth/sample size | Rewrite required; original six claimed metrics not established | 2, 3, 6 |
| R1.6 statistical rigor | Cluster intervals available for development; repeats/confirmatory evidence absent | 7 |
| R1.7 inconsistent numbers | Replace/rebuild from saved outputs, not arithmetic patching | 6, 7, 12 |
| R1.8 deterministic synthesis specification | Implemented behavior can now be specified; correctness/grammar not guaranteed | 5, 9 |
| R1.9 model agnosticism/local deployment | Local Qwen smoke partial evidence of portability; scope down performance claim | 1, 3 |
| R1.10 related work | Still 11 bibliography records; substantial literature/citation revision needed | 10 |
| R1.11 high-stakes overcorrection | Remove unsupported rates/safety conclusions; add consequences/failure cases | 2, 9 |
| R2.1 hallucination definition | Scope and taxonomy rewrite required | 1, 2, 10 |
| R2.2 dataset/scope | Detection evidence added; general hallucination/correction claims remain unsupported | 1–3, 8 |
| R2.3 TruthfulQA-specific rules | Disclose legacy design, seed-free/generic variants and remaining limits | 4, 5 |
| R2.4 determinism | Distinguish deterministic synthesis, hosted checking and temperature zero | 5 |
| R2.5 standard evaluation criteria | Separate correctness/faithfulness/responsiveness and label provenance | 2, 7 |
| R2.6 model IDs/table/phase confusion | Explicit models/experiments and corrected architecture/ablation explanation | 3, 5, 6 |
| R2.7 comparable techniques | Clearly identified adaptations; missing experiments acknowledged | 8, 10 |
| R2.8 generalization/method clarity | Scoped claims, precise methods, development-only conclusion | 1–5, 8 |
| R2.9 typos/prompts/closed-model context | Proofread, share prompts, discuss closed models without fabricated results | 3, 8, 10–12 |
| Editor 1/3 PLOS style/template | Conversion partial; final packaging/rendering still needed | 11 |
| Editor 2 code sharing | Verify complete reproducible release and truthful availability statement | 12 |
| Editor 4 supplementary upload/captions | Submission-system change plus end-of-manuscript captions | 11 |
| Editor 5 suggested citations | Evaluate relevance, not automatic inclusion | 10 |

## Recommended editing sequence

1. Freeze the evidence inventory and task/metric names; remove unsupported claims
   from title/abstract/contributions and the original result tables.
2. Rewrite Methods and Experimental Setup to match frozen run versions and the
   actual synthesis path, with pseudocode, configuration and sample tables.
3. Rebuild Results from the completed-only plotting data and local rerun; include
   uncertainty, failures/abstentions, negative controls and baseline limits.
4. Rewrite Discussion/Conclusion, add ethics, expand/correct related work, and
   finish availability/declarations/supporting information.
5. Compile/proofread and prepare the point-by-point response. Distinguish
   “addressed in text,” “supported by new data,” and “not completed.” Closing
   evaluation does not make every reviewer requirement empirically satisfied;
   the present evidence does not justify claiming that all objections are resolved.
