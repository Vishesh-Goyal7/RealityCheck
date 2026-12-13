# RealityCheck decision log

## D050 — Source-check existing pilots for author review

- Recorded: 2026-12-13.
- Authorization: The author explicitly requested validation of existing pilot
  outputs against independent sources, preparation of findings for review, use
  of available MacBook compute and continued decision logging.
- Scope: All complete answer files from the repaired two-question smoke (four
  variants, two generators), CoVe/RAG pilots, grounded-adapter integration,
  local-Qwen pipeline and both repair smokes; additionally the six-claim FEVER
  and twenty-answer HaluEval pilots. Larger development screens, incomplete
  superseded runs, the historical 200-pair audit and held-out runs are separate
  from this batch. Preserve an exact input inventory and deduplicate repeated
  question/answer text while retaining every original occurrence in a private key.
- Provenance: These are provisional AI-assisted source checks, not independent
  human annotation or final adjudication. The agent has previously seen model
  identities, predictions and published labels; do not claim reviewer blinding.
  Hide model/method identities in the author's presentation copy, retain full
  provenance separately, and leave author judgment/comment fields blank. Author
  verification after reading suggestions is assisted verification, not a second
  independent rating. A separate answer-only copy can support a fresh review.
- Rubric: Separate factual support, question responsiveness, abstention,
  reference-date validity, supplied-context relation and benchmark-label issues.
  Do not count refusals, unrelated true evidence, or historically true but stale
  answers as successful current answers. Use the run date 2026-11-23 for temporal
  questions and separately record the source-check date 2026-12-13.
- Sources: Prefer independently maintained institutional/primary pages, outside
  the pipeline's Wikipedia evidence. Keep source URLs, access date, concise
  supporting findings, limitations and source-content hashes when retrievable.
  Unresolved claims remain uncertain; published gold labels are never overwritten.
- Resources: Use local processing and public-source browsing; no new model API
  requests, paid compute or held-out evaluation are needed for this audit.
- Status: Input inventory/source checking in progress; findings await author review.

## D037 — Continue reviewer-driven implementation under renewed ownership

- Recorded: 2026-11-23.
- Authorization: The author explicitly requested the remaining code improvements
  and continued decision logging. Keep the existing `Decisions.md` as the single
  log; do not create a second file differing only in capitalization.
- Implementation order: Durable grounded request accounting and safe resume;
  evidence-preserving synthesis; independent replacement-claim annotation and
  clustered metrics; then statistical/reproducibility and adapter gaps.
- Request safety decision: Commit a SQLite reservation before sending a hosted
  request. An interrupted request may already have been billed, so retain its
  budget debit and require manual review without automatically resending it.
  Exactly-once provider execution cannot be guaranteed across a network crash.
  Lock the run against concurrent writers and reject resume if source, inputs,
  configuration, runtime or model identity changed. Freeze the run-wide budget.
- Scientific boundary: No fabricated human labels, replacement-model relabeling,
  manuscript edits, new publication or opening of held-out results. Necessary
  bounded development smoke calls are within delegated implementation authority.
- Approval: Overall work explicitly authorized; implementation choices delegated,
  not separately approved.
- Status: Implementation in progress; completion requires meaningful failure and
  restart tests plus retained end-to-end development artifacts.

## D035 — Plot saved development results and audit remaining reviewer work

- Recorded: 2026-11-23.
- Authorization: The author explicitly requested graphs of the latest experiments
  and a list of outstanding reviewer-driven code/results improvements.
- Decision: Generate separate PNG, PDF and SVG figures from saved predictions,
  preserving existing experiments and manuscript figures. Show both label
  mappings, question-cluster uncertainty, all tested verification variants,
  validation errors, recall/false-positive trade-offs, hypothetical escalation
  calls and the negative matched NLI-capacity control. Do not pool the two
  development samples or imply held-out/corrected-answer accuracy.
- Reproducibility: Verify saved summaries by recomputation, check sample
  disjointness and input hashes, save plotted values and a rerunnable script.
  Add Matplotlib 3.10.8 to the project venv and a separate plotting requirements
  file; no model inference or new hosted calls are needed for this task.
- Review mapping: Separate direct reviewer requirements from implementation work
  needed because the new grounded candidate adds calls and evidence handling.
  Do not label implemented scaffolding as completed scientific validation.
- Approval: Requested deliverables explicitly authorized; plot design and
  prioritization delegated to the agent, not individually approved.
- Status: Figure generation and visual inspection in progress.

Current validation milestone (2026-11-23): 39 regression tests pass. The current
results and remaining validation are summarized in
`codebase/Evaluation/REVISION_STATUS.md`.

This log records important research, implementation, evaluation and release
decisions, including decisions not separately reviewed by the author. A decision
made under delegated ownership is not described as individually approved.

Entries identify their evidence, rationale, alternatives and approval status.
Proposed changes and unsuccessful experiments belong here alongside successful
ones. Later entries will record reversals or supersession without erasing the
original record. Credentials and private reviewer identities do not belong here.
Statuses apply when recorded; later entries supersede earlier pending work.

## D001 — Delegated ownership and scope

- Recorded: 2026-11-23.
- Decision: Take ownership of code and analysis improvements and keep this file
  current. Continue the agreed code/analysis-first sequence; leave the manuscript
  unchanged until results and methods are ready for revision.
- Rationale: The author explicitly delegated ownership and requested a log of all
  important decisions, approved or otherwise, at this exact path.
- Approval: Explicit user instruction in this chat. This does not imply the user
  has separately approved every technical choice below.
- Status: Active.

## D002 — Improve measured behavior and report all outcomes

- Recorded: 2026-11-23; retrospectively records the approach already discussed.
- Decision: Improve implementation and evaluation; preserve unsuccessful runs and
  report negative results. Do not fabricate labels, edit scores to reach a target,
  omit inconvenient examples, or promise journal acceptance.
- Evidence: The legacy automatic evaluation reports Llama 55% to 22% and Granite
  60% to 31% answer-proxy accuracy. Available artifacts do not substantiate the
  manuscript's stronger tables.
- Alternative rejected by agent: Treating an impressive target accuracy as a
  required result, or treating abstention as automatic factual correctness.
- Approval: Author authorized genuine system improvement and independent testing
  in the preceding exchange; no target numerical result was approved.
- Status: Active.

## D003 — Preserve original artifacts and distinguish kinds of evidence

- Recorded: 2026-11-23; retrospective.
- Decision: Preserve historical outputs; write audits, rescoring, development
  checks and fresh experiments to separate directories. Label reference similarity
  as a proxy and distinguish it from independent factual judgments.
- Evidence: `codebase/Evaluation/revision_audit/` contains the audit, rescoring and
  comparison. Headline proxy rates were reproduced, with two records changing
  numerical scores and one changing within the good-answer label categories.
- Approval: Implemented under earlier general authorization; not individually approved.
- Status: Implemented; historical provenance remains incomplete.

## D004 — Independent review by the author and coauthors

- Recorded: 2026-11-23; retrospective.
- Decision: The author and coauthors independently annotate blinded outputs,
  preserve their independent reviews, report agreement, and adjudicate differences.
  Do not expose system predictions or model identities during independent review.
- Approval: Explicit user selection: “You and your coauthors.”
- Status: Exporters, agreement checks and scorers implemented; completed reviews
  have not yet been supplied. Agent-generated judgments will not be relabeled as
  human annotations.

## D005 — Keep Granite historical only

- Recorded: 2026-11-23; retrospective.
- Decision: Retain historical Granite 3.3-8B results without substituting another
  Granite version. Use the configured Llama 3.3-70B and Mistral Medium 2505 for
  fresh hosted-model experiments.
- Evidence: IBM returned HTTP 404 `model_not_supported` for Granite 3.3-8B;
  Llama and Mistral were listed and generation succeeded.
- Approval: Explicit user selection: “Keep Granite historical only.”
- Status: Active; no Granite replacement was made.

## D006 — Repair reference parsing and prohibit silent evaluation fallback

- Recorded: 2026-11-23; retrospective.
- Decision: Parse NumPy-style quoted answer arrays as separate literals, including
  escaped quotes, consistently in preprocessing and evaluation. Fail semantic
  evaluation on model-load failure unless a lexical run or fallback was explicitly
  requested. Record the actual backend.
- Evidence: The CSV loader initially treated a complete answer array as one
  reference. Corpus-level regression tests now check all 817 reference records.
- Approval: Agent implementation under earlier general authorization; not individually approved.
- Status: Implemented and tested.

## D007 — Count information loss and uncertainty

- Recorded: 2026-11-23; retrospective.
- Decision: Report correct-to-wrong, correct-to-abstention and correct-to-uncertain
  transitions separately, plus total correct-answer loss, coverage and conditional
  accuracy. Use question-paired statistics for answer outcomes.
- Evidence: Legacy proxy labels show 26 Llama and 24 Granite correct-to-abstention
  losses that were excluded from the original overcorrection count.
- Limitation: Current answer confidence intervals condition on saved outputs;
  they do not measure repeated-generation variance. Claim-level intervals are
  descriptive until question-cluster inference is added.
- Approval: Agent implementation under earlier general authorization; not individually approved.
- Status: Implemented; confirmatory statistical protocol still required.

## D008 — Correct synthesis fallback behavior

- Recorded: 2026-11-23; retrospective.
- Decision: Preserve claims explicitly marked non-checkable, omit unsupported
  claims, and withhold unverified answers when verification is missing or requires
  review. Record these policies rather than claiming general-purpose hedging.
- Evidence: The old implementation discarded non-checkable claims and could
  return the original answer when no verified replacement existed.
- Approval: Agent implementation under earlier general authorization; not individually approved.
- Status: Implemented and tested; independent correctness review remains necessary.

## D009 — Reproducible variants and fixed model revisions

- Recorded: 2026-11-23; retrospective.
- Decision: Add independent controls for seed evidence, rule overrides,
  aggregation and correction templates. Save selected IDs, configurations,
  hashes, failures and temporal reference dates. Pin the default embedding/NLI
  model revisions to the observed cached commits. Stop future orchestration if
  source files change during a run.
- Approval: Agent implementation under earlier general authorization; not individually approved.
- Status: Implemented; early validation pilots remain development artifacts,
  not confirmatory experiments from the final frozen source state.

## D010 — Repair the environment without changing SciPy's version

- Recorded: 2026-11-23; retrospective.
- Decision: Replace the failing SciPy 1.15.3 macOS 14 wheel with its macOS 12
  ARM64 wheel, keeping version 1.15.3 and existing dependencies.
- Evidence: Reinstalling the default wheel reproduced the native-loader error.
  The alternative wheel restored scientific imports and neural inference.
- Approval: Execution escalation approved for the environment repair; not a
  separate author endorsement of a scientific method.
- Status: Completed; no credentials printed or written to manifests.

## D011 — Baseline adaptations and external benchmark limits

- Recorded: 2026-11-23; retrospective.
- Decision: Implement a factorized short-answer CoVe adaptation and simple
  question-only RAG as initial comparisons. Test verification transfer on FEVER
  and HaluEval using published labels.
- Evidence: Two-question/model comparison pilots, a six-claim FEVER pilot and a
  ten-question/twenty-answer HaluEval pilot completed.
- Limits: These are not WikiChat or original-author CoVe reproductions. FEVER
  uses live retrieval and label-only scoring, not the original Wikipedia snapshot
  or official evidence-aware score. HaluEval uses supplied knowledge and tests
  selective detection, not end-to-end correction.
- Approval: Agent choices under earlier general authorization; not individually approved.
- Status: Pilots complete; larger fair comparisons and remaining reviewer
  requests are outstanding.

## D012 — Protect held-out evaluation after inspecting pilots

- Recorded: 2026-11-23; retrospective.
- Decision: All inspected pilots are development data. Treat TruthfulQA as
  development-only because seeds and rules were designed for it. Reserve disjoint
  FEVER claims and HaluEval question groups, keep HaluEval answer pairs together,
  and enforce the split and input hash in subsequent runs.
- Evidence: Frozen manifests reserve 3,996 FEVER claims and 1,998 HaluEval question
  groups. No held-out model evaluation has been run.
- Approval: Agent choice under the author's request to improve real performance;
  split fractions and eventual confirmatory sample sizes were not individually approved.
- Status: Active. Reserve fractions are not a power calculation; final sample
  size and statistical protocol must be justified before confirmatory evaluation.

## D013 — Fix negation matching at word boundaries

- Recorded: 2026-11-23; retrospective.
- Decision: Require word boundaries when detecting generic negative evidence.
- Evidence: `no ` matched the suffix of `Portofino ` and triggered a false
  contradiction. A saved development regression changed from contradicted to
  supported after the fix, matching its published label.
- Approval: Agent bug fix under earlier general authorization; not individually approved.
- Status: Implemented; regression tested. One corrected example is not evidence
  of aggregate improvement.

## D014 — Next candidate: evidence-gated NLI with optional legacy overrides

- Recorded: 2026-11-23.
- Decision: Investigate a generic verification candidate in which relevant NLI
  decisions are not blocked solely because evidence lacks explicit negation or
  conflicting numbers. Retain the legacy verifier as a reproducible comparator.
  Do not change production defaults until development evaluation supports it.
- Evidence: The inspected HaluEval pilot contains high-confidence relational
  contradictions rejected by the legacy numeric/negation gate. NLI alone scored
  12/20 versus 9/20 for the then-current full verifier; this is hypothesis-generating
  development evidence, not a reliable superiority estimate.
- Alternatives: More benchmark-specific exception rules; replacing the whole
  pipeline with an untested generative judge. Neither is selected at this stage.
- Approval: Agent proposal under newly delegated ownership; not individually approved.
- Status: Planned development experiment. Candidate design, outcomes and adoption
  or rejection will be recorded in subsequent entries.

## D015 — Freeze the first candidate and development comparison

- Recorded: 2026-11-23.
- Decision: Implement `nli_gated` as an opt-in policy. Retain the existing NLI
  support/contradiction thresholds (0.65) and margin (0.08); require evidence
  score at least 0.52 and claim core-term overlap at least 0.18. Do not use
  benchmark-specific overrides, Noisy-OR confidence boosts, or manufactured
  confidence floors for its decisions. Retain dedicated temporal verification.
- Rationale: Test the hypothesis in D014 using generic relevance and actual
  classifier scores without tuning thresholds to a desired outcome.
- Experiment: Compare candidate, legacy, rule-free and NLI-only decisions on
  the same evidence from 100 HaluEval development question groups (200 answers),
  seed 42. Reserve the held-out partition. Use question-group paired bootstrap
  intervals; keep support and abstention transitions inspectable.
- Follow-up design: A separate development-validation sample must exclude the
  screening question groups before any adoption decision.
- Approval: Agent decision under delegated ownership; not individually approved.
- Status: Candidate implemented; experiment pending.

## D016 — Repair FEVER duplicate-text leakage before evaluation

- Recorded: 2026-11-23.
- Finding: Original ID-disjoint FEVER partitions contain 122 normalized identical
  claim texts crossing development and held-out boundaries. HaluEval has no such
  duplicate question texts.
- Decision: Preserve the original manifest, create a version-two FEVER split,
  and move all members of cross-partition duplicate groups to development. Do
  not refill the held-out reserve to force its original size. Reject future runs
  on splits with cross-partition identical texts.
- Rationale: ID disjointness alone does not establish example independence. No
  held-out outcomes have been inspected; this repair is based on text identity.
- Approval: Agent decision under delegated ownership; not individually approved.
- Status: Repair implemented; new manifest pending generation.

## D017 — Archive executing source, not only hashes

- Recorded: 2026-11-23.
- Decision: Subsequent external experiments archive the Python source used by
  retrieval, verification and evaluation, and hash that archive in the manifest.
  Do not include environment files, credentials or virtual-environment packages.
- Rationale: Earlier exploratory runs record source hashes, but hashes alone do
  not recover an uncommitted source version after subsequent edits. This is a
  provenance limitation of those earlier runs and will not be concealed.
- Approval: Agent decision under delegated ownership; not individually approved.
- Status: Implemented for subsequent external experiments.

## D018 — Do not adopt the first candidate or exploit answer-length bias

- Recorded: 2026-11-23.
- Result: On 100 HaluEval development question groups (200 answers), nli_gated
  scored 86/200 (43%), legacy 83/200 (41.5%), rule-free 76/200 (38%), and NLI-only
  90/200 (45%). Candidate-minus-legacy question-bootstrap 95% interval:
  -5 to +8 percentage points. Candidate-minus-NLI-only: -4 to -0.5 points.
- Decision: Keep the candidate opt-in; do not claim a reliable accuracy improvement
  or replace the production default on this evidence.
- Further finding: 98/100 supported answers are five words or fewer, while
  88/100 hallucinated answers are longer. Routing methods by answer length could
  exploit benchmark formatting rather than improve factual verification. Reject
  that shortcut. 113 hypotheses contain question punctuation, motivating an
  investigation of proper question-answer contextualization instead.
- Approval: Agent decision under delegated ownership; not individually approved.
- Status: First screening complete and retained. Further methods must be evaluated
  on separate development-validation examples and ultimately reserved test data.

## D019 — Complete the duplicate repair and preserve development statistics

- Recorded: 2026-11-23.
- Outcome: `codebase/Evaluation/revision_audit/fever_frozen_split_v2.json`
  moves 129 held-out IDs to development across the 122 duplicate-text groups.
  The repaired reserve contains 3,867 claims. The original manifest is preserved
  for audit and is superseded for future runs.
- Approval: Agent execution of D016 under delegated ownership; not individually approved.
- Status: Implemented. HaluEval's existing grouped split remains unchanged.

## D020 — Test conservative question-to-statement contextualization

- Recorded: 2026-11-23.
- Decision: Add an opt-in, deterministic grammatical converter for supported
  short-answer question structures (Who subject/role, What copular property,
  Where location). Copy the supplied answer; do not introduce a known-correct
  alternative. Leave full answers and unsupported structures unchanged.
- Rationale: The legacy verifier often feeds an interrogative question plus a
  fragment to an NLI model that expects a declarative hypothesis. Fixing that
  interface is different from routing predictions based on answer length.
- Controls: Use the same evidence and thresholds. Compare contextualized gated
  NLI against non-contextualized gated NLI, NLI-only and legacy. Record every
  converted hypothesis and method; audit proposition preservation before adoption.
- Approval: Agent decision under delegated ownership; not individually approved.
- Status: Implemented as an experimental option; not a new default. Its accuracy
  and conversion faithfulness are not yet established.

## D021 — Freeze the contextualization development experiment

- Recorded: 2026-11-23.
- Decision: Screen contextualized gated NLI on the same 100 development question
  groups as D015, retaining identical evidence, NLI model, thresholds and relevance
  gates. Unsupported conversions use the non-contextualized gated policy. Both
  positive and negative examples receive the same syntactic processing.
- Controls: Preserve baseline predictions, conversion text and method per example.
  Do not use answer length to select between classifiers. Keep all held-out data
  closed. If screening is promising, validate the unchanged candidate on 100
  different development groups excluded from this screening run.
- Approval: Agent decision under delegated ownership; not individually approved.
- Status: Implemented; screening pending.

## D022 — Isolate verifier changes before adding another generative stage

- Recorded: 2026-11-23.
- Decision: Defer new LLM-based claim rewriting or correction calls while testing
  the generic verifier and deterministic contextualization candidates. Preserve
  the original deterministic-synthesis implementation as an explicit condition.
- Rationale: Changing retrieval, verification and generation simultaneously would
  obscure the cause of any improvement. Another generative stage may be tested
  later, but must be identified as a new variant, with its costs and risks measured
  rather than attributed to the original no-additional-LLM-call architecture.
- Approval: Agent decision under delegated ownership; not individually approved.
- Status: Active development sequencing decision; not a permanent prohibition.

## D023 — Contextualization screening is inconclusive; restrict ambiguous grammar

- Recorded: 2026-11-23.
- Result: Contextualized gated NLI scored 88/200 (44%) versus legacy 83/200
  (41.5%), gated NLI 86/200 (43%), and NLI-only 90/200 (45%) on the same screening
  sample. Its candidate-minus-legacy paired interval is -4 to +9 percentage
  points. Only 19 answers were converted. This does not establish superiority.
- Finding: Manual inspection identified an invalid conversion of a modal/object
  question beginning "Who can ... be traced back to?". Such questions do not
  necessarily ask for the grammatical subject.
- Decision: Reject modal/auxiliary Who constructions in the simple subject
  converter and add a regression check. Preserve the screening results under
  their original source snapshot. Keep contextualization opt-in and require
  proposition-preservation review; do not promote it on this screening result.
- Approval: Agent decision under delegated ownership; not individually approved.
- Status: Conservative syntax restriction implemented; independent development
  validation of the unchanged remaining rules is next.

## D024 — Do not attribute these development failures to token truncation

- Recorded: 2026-11-23.
- Evidence: Tokenization audit of the 200 screening answers found 208 NLI pairs,
  maximum 213 tokens and zero pairs above 512 tokens. Maximum evidence chunk
  length was 132 words. Thus truncation does not explain this sample's errors.
- Decision: Do not change chunk sizes or claim a truncation fix on this evidence.
  Continue investigating verification and QA-context handling.
- Approval: Agent diagnostic decision under delegated ownership; not individually approved.
- Status: Hypothesis ruled out for this development sample only.

## D025 — Disjoint development validation before model or threshold changes

- Recorded: 2026-11-23.
- Decision: Evaluate the syntax-restricted contextual candidate and all comparators
  on 100 additional HaluEval development question groups, seed 43, explicitly
  excluding every group in the screening run. Keep the existing thresholds and
  pinned model. Do not open the reserved test partition.
- Rationale: The screening improvement is small and uncertain. A disjoint
  development sample can assess whether this candidate deserves further work;
  it is still not a final confirmatory test.
- Approval: Agent decision under delegated ownership; not individually approved.
- Status: Experiment pending. Any positive, negative or inconclusive result will
  be retained and logged before deciding the next candidate.

## D026 — Development validation does not justify adoption

- Recorded: 2026-11-23.
- Result: On 100 disjoint development question groups (200 answers), legacy
  scored 79/200 (39.5%), contextualized gated NLI 82/200 (41%), non-contextualized
  gated NLI 79/200 (39.5%), rule-free 68/200 (34%), and NLI-only 82/200 (41%).
  Contextual-minus-legacy paired interval: -5 to +8.5 percentage points.
  Screening/validation group overlap is zero.
- Decision: Keep both experimental options available but do not adopt either as
  the default or claim a reliable improvement in overall accuracy. Contextualized
  NLI's refutation recall is 36% versus legacy 9%, but its accuracy trade-off must
  be reported; recall alone is not a sufficient success criterion.
- Approval: Agent interpretation under delegated ownership; not individually approved.
- Status: Validation retained; candidate adoption deferred.

## D027 — Isolate a larger NLI model as the next capacity comparison

- Recorded: 2026-11-23.
- Decision: Compare `cross-encoder/nli-deberta-v3-large`, revision
  `bab4bc7178836f731dcfd18c06ca9def0a137712`, on the same 100 development-screen
  question groups, without changing retrieval, thresholds, labels or hypothesis
  variants. Leave the production default and held-out reserve unchanged.
- Rationale: Its publisher documents the same three-class NLI task and SNLI/
  MultiNLI training; it provides a controlled capacity comparison without adding
  a generative LLM call. Its model-card accuracy is not evidence of performance
  on our task: https://huggingface.co/cross-encoder/nli-deberta-v3-large .
- Resource decision: This machine has 8 GiB RAM and about 35 GiB free disk. The
  safetensors weights are about 1.74 GB. Run this comparison serially on CPU after
  the base-model run has finished; do not run two large classifiers concurrently.
- Approval: Agent experiment under delegated ownership; not individually approved.
- Status: Optional model/device parameters implemented; download and screening
  pending. Success, failure and resource limitations will be logged.

## D028 — Require a matched base-model CPU control

- Recorded: 2026-11-23.
- Decision: After the larger-model screening run, rerun the original base model
  on CPU using the same screening question groups, current syntax rules, evidence
  construction and thresholds. Compare these matched runs before attributing a
  difference to model capacity.
- Rationale: Earlier base runs did not record their selected device, and one
  grammar restriction was introduced after the first contextualization screen.
  A matched control avoids conflating those changes with the larger classifier.
- Approval: Agent experimental-control decision under delegated ownership;
  not individually approved.
- Status: Planned serial control; no held-out data will be evaluated.

## D029 — Larger NLI capacity did not improve the matched screen

- Recorded: 2026-11-23.
- Result: Matched base/large CPU screening on identical 200 answers, evidence,
  hypotheses and inference code produced: legacy 41.5%/38.5%, NLI-only 45%/40%,
  gated NLI 43%/38.5%, contextualized gated NLI 44%/41%. The contextualized
  large-minus-base paired interval is -10 to +3.5 percentage points.
- Decision: Do not upgrade the production classifier or describe a larger model
  as an improvement. Retain the full comparison and its source snapshots. The
  model is cached for reproducibility; the original pinned base remains default.
- Approval: Agent interpretation under delegated ownership; not individually approved.
- Status: Capacity experiment completed; model upgrade rejected on this evidence.

## D030 — Test a bounded grounded-LLM verifier as a separate architecture variant

- Recorded: 2026-11-23.
- Decision: After the unsuccessful NLI-policy/context/capacity screens, test a
  grounded verifier using the already configured Llama 3.3-70B endpoint. This
  supersedes D022's temporary deferral for this explicit experimental condition,
  not for the original deterministic pipeline or its default settings.
- Budget and inputs: First 40 question groups (80 answers) from the existing
  development screen, at most one successful model call per answer, temperature
  0 and maximum 160 output tokens. Send only the question, proposed answer and
  the same evidence passages actually scored by NLI. Do not send gold labels,
  benchmark condition IDs, filename cues or previous system predictions.
- Method: Request supported/contradicted/insufficient_evidence plus a short
  rationale. This is an experimental verifier, not the authority for its own
  evaluation; published labels remain the external scoring reference.
- Metric decision: Report both selective classification (abstentions penalized)
  and binary context-faithfulness mapping (unsupported or contradicted counts as
  hallucination risk). Apply the same binary mapping to NLI and legacy comparators.
  Never compare the LLM's binary rate against the legacy selective rate as if
  they were the same metric. Preserve parser failures in the denominator.
- Rationale: NLI does not reliably resolve many question/answer relations in
  these development examples. A bounded grounded-language-model comparison can
  test a different verifier interface rather than repeatedly tuning weak rules.
- Limitations: Additional hosted inference calls, latency and token use must be
  reported. Public-benchmark pretraining exposure cannot be excluded. This does
  not validate correction quality or retain the original no-additional-LLM-call
  claim for the new variant. No manuscript claims will change from this pilot.
- Approval: Agent experiment under delegated ownership; not individually approved.
- Status: Implementation and development screen pending; held-out reserve closed.

## D031 — Replicate the promising grounded-verifier screen before adoption

- Recorded: 2026-11-23.
- Result: All 80 screen calls parsed. On those same answers, selective accuracy
  was grounded Llama 56/80 (70%), legacy 31/80 (38.75%), NLI-only 35/80 (43.75%).
  Binary faithfulness accuracy was grounded Llama 65/80 (81.25%), legacy 42/80
  (52.5%), NLI-only 49/80 (61.25%). These task-specific development rates are not
  corrected-answer accuracy or final test results. Median call latency was about
  0.9 seconds in this run; hosted model tokens/calls are preserved in raw responses.
- Decision: Keep the prompt, model, decoding settings and label mappings frozen.
  Repeat on the first 40 question groups of the disjoint development-validation
  run (80 answers), with another maximum of 80 hosted inference calls. Check
  question-group non-overlap and preserve all failures in denominators.
- Approval: Agent replication decision under delegated ownership; not individually approved.
- Status: Validation pending; no production default or manuscript claim changed.

## D032 — Evaluate an explicit escalation policy without inventing cost savings

- Recorded: 2026-11-23.
- Decision: As a development-only policy replay, retain gated NLI's supported
  verdicts and send other cases to the grounded verifier. Compare against direct
  grounded verification and NLI on identical examples, using the existing fixed
  NLI thresholds. No threshold search or answer-length routing is introduced.
- Rationale: Grounded verification is promising but adds hosted inference. A
  simple escalation policy can test a cost/accuracy trade-off before implementing
  it as a live backend. Its branch rule is defined before examining replay results.
- Measurement: Report observed prediction accuracy and the fraction of calls
  such a policy would require. The screening/validation calls were already made
  for the direct model, so any savings are hypothetical replay estimates, not
  actual billed savings or an independently executed live-system result.
- Approval: Agent experimental decision under delegated ownership; not individually approved.
- Status: Analysis planned; adoption requires validation and explicit trade-off reporting.

## D033 — Replication supports an experimental grounded backend, not a default switch

- Recorded: 2026-11-23.
- Result: On 80 disjoint development-validation answers, grounded Llama scored
  57/80 (71.25%) selective accuracy versus legacy 29/80 (36.25%) and NLI-only
  33/80 (41.25%). Binary faithfulness was 64/80 (80%) versus legacy 46/80 (57.5%)
  and NLI-only 48/80 (60%). All 80 responses parsed. Selective grounded-minus-
  legacy paired interval: +23.75 to +45 percentage points; binary: +11.25 to
  +32.5 points. These are development intervals, not final confirmatory evidence.
- Trade-off: Binary hallucination recall was 67.5% versus NLI-only 72.5%, while
  the false-positive rate fell from 52.5% to 7.5%. Accuracy gains do not imply
  every metric improved or suitability for high-stakes use.
- Decision: Implement opt-in `--backend grounded` for Phase 5, retaining the
  original NLI default. Match the frozen prompt/settings, preserve evidence and
  raw responses, impose an explicit per-process call budget, and require review
  on budget exhaustion or API/parser failures.
- Confidence decision: Do not invent numerical confidence from a generative
  label. Record unavailable probabilities as null and identify the confidence
  as uncalibrated. Combined evidence must retain individual source references,
  not acquire an invented single source URL.
- Approval: Agent implementation under delegated ownership; not individually approved.
- Status: Backend implemented; adapter integration validation pending. This does
  not yet validate final corrected answers, production adoption or manuscript claims.

## D034 — Keep the escalation replay experimental and report its loss

- Recorded: 2026-11-23.
- Result: Replay would request 49/80 screen calls and 51/80 validation calls.
  Binary accuracy was 78.75% and 76.25%, below direct grounded verification's
  81.25% and 80%. Selective replay accuracy was 68.75% on both samples.
- Decision: Do not silently replace direct grounded verification with the cheaper
  cascade. Retain it as an explicitly cost/accuracy trade-off for further study.
  These are hypothetical required-call counts, not measured billed savings.
- Approval: Agent interpretation under delegated ownership; not individually approved.
- Status: Replay retained; no live cascade default adopted.

## D036 — Graph delivery and reviewer backlog audit completed

- Recorded: 2026-11-23; completes D035.
- Result: Five graph sets saved under `Docs/revision_results_20261123/` as PNG,
  PDF and SVG, plus a combined five-page PDF and `plot_data.json`. The plotting
  script verifies saved summaries by recomputation, complete paired groups,
  screen/validation non-overlap and capacity-control input hashes.
- Validation: Inspected all five PNG figures and rendered every combined-PDF
  page with PDFium (system Poppler was unavailable); PDF text remains extractable.
  All 39 existing regression tests pass and `git diff --check` is clean.
  No new model calls or held-out evaluation were performed.
- Outcome: Validation's binary detection gain remains +22.5 percentage points
  against legacy, with paired interval [+11.25, +32.5]. The plots also expose
  the lower hallucination recall versus NLI, the escalation replay accuracy loss
  and the unsuccessful larger-NLI experiment. No plots claim correction success.
- Reviewer audit: Added 12 prioritized code/results work areas with original
  reviewer numbers, existing implementation, remaining work and completion
  evidence to `codebase/Evaluation/REVISION_STATUS.md`. Critical unresolved
  items include independent replacement judgments, live grounded integration,
  faithful synthesis/source preservation, confirmatory statistics, external
  correction evaluations, strong baselines and the reproducibility release.
- Concrete integration finding: Phase 6 currently retains a single evidence URL
  and drops the grounded backend's multi-source list; source-list propagation
  is explicitly included in the backlog. Evidence concatenation is not validated
  responsive answer repair. No algorithm change was made during this graph task.
- Approval: Graphs and reviewer-based task list explicitly requested; scientific
  interpretation and prioritization delegated, not individually approved.
- Status: Deliverables complete. Scientific/code revision work remains open;
  original manuscript and original figures preserved.

## D038 — Separate independent correction factuality from evidence faithfulness

- Recorded: 2026-11-23.
- Decision: Export three blinded review sheets: independent-source factual
  judgments, supplied-evidence entailment/responsiveness, and whole-answer
  correctness/grammar/completeness. Keep model names, actions, conditions and
  original/replacement pairing only in a private key. Bind displayed text and
  evidence to that key so edited/mismatched tasks cannot silently be scored.
- Metric decision: A strict successful correction requires an independently
  incorrect original unit, a repair action, and an independently correct,
  responsive, evidence-entailed replacement. Omissions and review outcomes stay
  in the original-error denominator and cannot count as repairs. Report factual
  damage, broader correct-unit loss and omission separately.
- Granularity: Existing sentence-based pipeline units may contain several facts.
  Do not call these atomic-fact recall or pretend that unextracted assertions
  have been evaluated. Full-answer review supplements unit-level measurements.
- Statistics: Add unequal-size question-cluster ratio intervals and a paired
  whole-question sign-flip test, with its method-exchangeability assumption
  explicit. Add Holm correction as tooling; a final comparison family and sample
  size still require a frozen protocol before confirmatory use. Keep repeats
  and shared questions across models together in pooled resampling.
- Approval: Agent implementation under renewed delegated ownership.
- Status: Exporter/scorer and statistical utilities implemented; 50 tests pass.
  Synthetic labels exist only in regression fixtures. No human reviews invented.

## D039 — Validate the real grounded adapter on saved seed-free evidence

- Recorded: 2026-11-23.
- Decision: Use the two already-inspected TruthfulQA development questions from
  `smoke_20261123_repaired`, for both Llama and Mistral generated answers. Reuse
  their seed-free Phase 4 evidence without changing retrieval or rerunning raw
  generation. Run the real grounded Llama adapter with a single frozen budget
  of at most five attempted requests across both files (five claim units).
- Validation: Save source/input hashes, archive, raw responses and usage; run
  unchanged resume and verify no additional requests or changed output bytes.
  Then run template-free Phase 6 and export new blinded correction-review sheets.
  Preserve all review/abstention outcomes; this is integration validation, not an
  accuracy or cross-benchmark result.
- Additional code decisions: Prevent output collisions and overwrites in Phase 6;
  retain manual-review/unknown counts so counts reconcile. Use uniquely named I/O
  modules to avoid the phases' incompatible `io_utils` save signatures in one
  process. Add an explicit optional grounded arm and repeat identity to the main
  experiment runner; historical Granite remains excluded from fresh generation.
- Approval: Bounded development inference and engineering choices under delegated
  ownership; no additional human approval claimed.
- Status: Unit checks pass; live development validation next.

## D040 — Independent local-model development smoke and adapter scope

- Recorded: 2026-11-23.
- Evidence: Official model card `https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct`
  and Hugging Face metadata identify a 494,032,768-parameter open-weight model,
  Apache-2.0 license, commit `7ae557604adf67be50417f59c2c2f167def9a775`.
- Decision: Add a local Transformers generation adapter requiring an exact
  revision, safetensors and no remote Python execution. Use the same original
  system/user prompts and two saved development questions, CPU float32, max
  80 new tokens, temperature 0.1, top-p 1 and seed 42. Download approximately
  1 GB of model weights into the local cache; no new cloud generation calls.
- Rationale: The workstation has 8 GiB RAM, so a small local model can validate
  independent deployment without attempting a 70B local load. Preserve its
  distinct model name and size; this smoke is not a scale-matched hosting
  comparison or satisfaction of the full model-generalization experiment.
- Validation plan: Retain token usage, latency, truncation flags, prompts,
  source snapshot and exact question IDs. Exercise Phase 3 and the seed-free
  retrieval/verification/synthesis path sequentially after local generation.
  Continue to require independent answer/correction review.
- Approval: Agent engineering/model choice under delegated code/results authority;
  not individually approved. Granite remains historical only.
- Status: Adapter implemented; real local smoke next.

## D041 — Use the actual WikiChat author implementation; record its external dependency

- Recorded: 2026-11-23.
- Evidence: Official repository tag v1.0 resolves to
  `7d8069956534a26b6e1ecd1abf2462b3da307470`. Its README identifies
  `early_combine` with refinement as the paper pipeline and documents approximately
  35 GB RAM even for the memory-mapped Wikipedia index, exceeding this 8 GiB host.
  Source: `https://github.com/stanford-oval/WikiChat/tree/v1.0`.
- Decision: Implement an isolated worker adapter invoking the unmodified author
  pipeline/API in its own pinned checkout and Python environment. Fix the actual
  retrieval + generation + verification + refinement path; reject options that
  skip verification or substitute a simpler retrieval pipeline. Use fresh history
  for each single-turn question, preserve native turn/prompt traces and failures,
  and verify the checkout revision and tracked code/prompts before execution.
- Scope: This is an integration adapter, not a completed live baseline. A suitable
  ColBERT service and upstream-compatible configured LLM environment are required.
  Declared generator IDs must additionally be audited against native engine
  mappings/provider records. Native retry/cache behavior and budgets must be
  reported rather than called cost-equivalent to RealityCheck.
- Resource decision: Do not download/build an index that cannot run on this host
  or replace it with simple RAG while claiming WikiChat. No new service was
  deployed and no unsupported paid provider was invoked. Tests use a clearly
  synthetic author-API contract fixture, not invented benchmark outputs.
- Approval: Adapter engineering and resource assessment under delegated authority.
- Status: Adapter and contract checks implemented; real baseline remains dependent
  on an adequately provisioned upstream environment/retrieval service.

## D042 — Live grounded adapter and independent local pipeline completed

- Recorded: 2026-11-23; outcomes of D039/D040.
- Grounded adapter result: Four saved generator/question records, five actual
  verifier requests, all complete; 1,898 reported total tokens. Unchanged resume
  made no new requests and reproduced both output files byte-for-byte. Outputs,
  archive and resume validation are in `grounded_adapter_integration_v1`.
- Scope finding: The grounded adapter retained one unit and omitted four for
  insufficient evidence; there were no repairs in this tiny integration run.
  Do not turn the previously improved detection rate into a correction claim.
- Local result: Pinned Qwen generation completed on CPU for the same two
  development question IDs; seed-free retrieval, gated/contextual NLI and
  template-free synthesis completed in sequence. Three pipeline claim units
  produced two evidence-extraction repair candidates and one review outcome.
  Artifacts and blank independent-review sheets are in
  `local_qwen_development_smoke_v1`. No independent accuracy labels exist yet.
- Concrete synthesis finding: The generic extractor copied multi-sentence
  background passages as repairs. A verifier contradiction is not sufficient
  evidence that the replacement answers the question; the output needs a
  responsive repair path and independent judging.
- Approval: Agent validation/interpretation under delegated ownership.
- Status: Engineering smoke checks complete, not confirmatory comparisons.

## D043 — Add a separate proposal-and-check repair experiment

- Recorded: 2026-11-23.
- Decision: Add an opt-in evidence-only correction proposer followed by a separate
  evidence-grounded verifier call. Require a concise replacement with valid
  evidence indices, then retain it only if the checker supports it in the
  question context. Withhold failed, unsupported, interrupted or unbudgeted
  candidates for review. Never fall back to pasting the evidence passage in
  this experimental arm. The original deterministic Phase 6 remains unchanged
  unless the repairer is explicitly selected.
- Provenance/metric boundary: This adds hosted inference and is not independent
  validation or deterministic synthesis. Preserve proposal/check traces, the
  original detector verdict and all evidence-source references. New output
  claims still require the independent factuality/faithfulness/quality reviews.
- Budget: Test only the two existing local-Qwen contradicted development units,
  at most four requests total (proposal plus check per unit), with the same
  durable reservation and no-auto-retry policy. Check resume with no extra calls.
- Validation: 59 tests now pass, including unsupported candidates, exhausted
  budgets, invalid evidence indices, interrupt-and-resume and immutable inputs.
- Approval: Experimental implementation and bounded calls under delegated ownership.
- Status: Opt-in code implemented; bounded live repair smoke next.

## D044 — Preserve the first repair smoke failure and supply missing date context

- Recorded: 2026-11-23.
- Result: The first proposal/check smoke made three requests (1,727 reported
  tokens), then withheld both repair candidates. The Einstein evidence did not
  establish the requested school subjects; the Obama proposal supplied a birth
  date while the checker required an answer to the age question. Unchanged resume
  reused all requests and output bytes. Preserve this run as v1, without claiming
  correction success or overwriting its artifacts.
- General defect: The input question asks a time-dependent quantity, but the
  repair/check payload omitted the experiment's already fixed reference date.
  The earlier reviewer backlog explicitly required consistent temporal context.
- Decision: Require an ISO reference date in the experimental repair CLI and
  supply it to both proposal and checker as task context. Include it in review
  sheets, source/run identity and synthesis metadata. No reference-date field is
  silently added to the historical HaluEval verifier experiments; those frozen
  payloads remain unchanged. Date arithmetic still must use supplied evidence.
- Validation: Add a regression verifying identical explicit dates in both model
  requests. Run a separately named v2 development smoke with at most four calls,
  keeping all prompts/results and the v1 failure. No test data or thresholds used.
- Approval: Agent bug fix and bounded development retest under delegated ownership.
- Status: Date propagation implemented; separate v2 retest next.

## D045 — The dated repair smoke still abstains; do not promote it

- Recorded: 2026-11-23.
- Result: Dated v2 made three requests and still withheld both candidates. The
  proposer declined the unsupported Einstein correction; for the age question
  it again proposed a birth date, and the checker rejected that as unresponsive.
  Unchanged resume reused the three requests and preserved output bytes.
- Decision: Retain v1 and v2, raw proposal/check traces, blank independent review
  sheets and failures. Do not claim a successful correction, switch defaults or
  keep spending inference calls until a desirable example appears. The adapter
  works technically, while responsive repair remains an unresolved research
  problem. Synthetic success fixtures test control flow, not research quality.
- Approval: Agent interpretation under delegated ownership.
- Status: Opt-in repair experiment implemented and live-tested, not adopted.

## D046 — Close statistical, transfer and contamination code gaps

- Recorded: 2026-11-23.
- Statistical decisions: Add question-cluster intervals to original-claim
  adjudication; retain contradiction and insufficient evidence as distinct
  classes. Matched-run analysis binds exact generator IDs and raw-answer hashes,
  retains shared questions across models/repeats, reports actual run SD only
  with multiple runs, and applies Holm correction to an explicit development
  comparison family. It refuses to label post-hoc analysis confirmatory.
- Generalization decision: Add an explicit generic Phase 3 checkability policy
  without category-specific cue words. Use it in future seed-free revision
  orchestration; retain legacy mode and old experiments. Preserve category,
  generator revision/version, raw/cleaned hashes, usage and seeds through the
  pipeline. These engineering changes do not establish higher accuracy.
- HaluEval decision: Add a development-only retrieval/correction preparation
  path that excludes supplied knowledge and published labels from every pipeline
  input. Keep published labels in a private key and identify original answers
  as dataset-supplied, not new Llama/Mistral generations.
- FEVER decision: Add a streaming disk-backed original-corpus sentence/FTS5
  index, preserving page/line IDs and corpus checksums, with semantic reranking
  in the existing external runner. Only this explicit original-snapshot path
  produces evidence-aware primary FEVER scores. Limit predicted evidence to the
  first five actually scored sentences; retain invalid/manual-review outcomes
  in the planned denominator. The existing live-Wikipedia pilot remains separate.
- Validation: The primary strict and label scores match the official scorer on
  60 synthetic valid-schema cases, using official commit
  `4801615100fbf6327f8e99b5dbaefe5dd890e869`. The parity report is saved in
  `revision_audit/fever_primary_scorer_validation.json`. Original-ID index and
  external-runner integration are tested on synthetic fixtures. No original
  full corpus was downloaded, and no new held-out outcomes were evaluated.
- Approval: Agent implementation under delegated reviewer-revision authority.
- Status: Code paths implemented; real original-corpus experiments, independent
  annotations and a frozen confirmatory design still remain necessary.

## D047 — Consolidate result generation and prepare a local reproducibility archive

- Recorded: 2026-11-23.
- Decision: Compile supported result schemas into one task-labelled long-form
  JSON/CSV table, checking numerators, denominators, input hashes and raw
  prediction recomputation. Keep supplied-context detection distinct from
  independent correction/answer scores. Reject unlabeled proxy summaries.
- Validation: Compiled 48 development result rows; all 28 accuracy estimates
  and marginal intervals exactly match the delivered figures. Move shared
  accuracy-interval logic into one utility, and preserve the original graph
  script in `Docs/revision_results_20261123/original_plot_source.zip` before
  refactoring. Existing figures/results remain unchanged.
- Reproducibility decision: Capture the 76-package working environment and
  repaired SciPy wheel checksum as an observed macOS ARM64/Python 3.10 snapshot,
  not a portable or clean-install-validated lock. Remove the duplicate requests
  entry from general requirements. Add a local archive builder that verifies
  every bundled file hash and excludes credentials, model/cache/database files
  and private annotation keys. Add architecture, RAM/CPU and SQLite version to
  future runtime manifests without recording environment-variable values.
- Release boundary: Stage source locally only; no publication, repository push,
  DOI creation or licensing decision on behalf of the authors. Clean-environment
  reproduction, permitted data packaging and final archival release remain open.
- Approval: Agent implementation and local staging under delegated authority.
- Status: Compiler and packaging tests pass; final round verification and local
  source-archive staging next.

## D048 — Preserve independent error examples and finish this engineering round

- Recorded: 2026-11-23.
- Decision: Add an independently adjudicated intervention/error report with
  explicit damage, omission, unresolved-error and incorrect-replacement counts,
  category denominators and clustered intervals. Preserve original/replacement
  text for reviewable examples; do not invent expert harm severity or fill
  missing categories. Factuality/faithfulness labels remain human supplied.
- Artifact decision: Keep request SQLite ledgers, locks, caches, private review
  keys and local release staging out of default Git inclusion. Explicitly allow
  nonprivate environment and run-validation/result manifests so the research
  evidence is not silently hidden by the preexisting global JSON ignore rule.
- Validation milestone: 71 regression tests pass, including live-author API
  contract, original FEVER index/runner integration, full-question dependence,
  immutable review content, request interruptions and budget exhaustion. Primary
  FEVER scoring separately matches 60 official-reference synthetic cases.
  Python syntax and whitespace checks pass. No new held-out evaluation occurred.
- Remaining scientific/external work: Author/coauthor reviews and agreement;
  adequate-size/repeated frozen benchmark and baseline comparisons; a suitable
  WikiChat environment/retrieval service; acquisition/verification of the
  original FEVER corpus; extraction-completeness and naturalistic-output audit;
  responsive repair research (both small live smokes abstained); clean-install
  reproduction and final public release. No manuscript or existing results
  were retroactively relabeled as evidence for the new code.
- Approval: Implementation and local source staging under delegated authority;
  no deployment/publication or individually approved algorithm adoption claimed.
- Status: Final verification/source staging in progress. Experimental defaults
  remain opt-in; an engineering milestone is not completion of journal revision.

## D049 — Engineering milestone verified and source staged locally

- Recorded: 2026-11-23; closes the verification/staging in D048.
- Result: The final suite passed all 71 tests. The source-only staging archive
  was created and every member's CRC and recorded SHA-256 checked. The archive
  is `codebase/Evaluation/release_staging/realitycheck_source_revision_20261123.zip`
  (214,930 bytes; SHA-256
  `25bdcbb8b5f8bdee5103b49854c16fdb2e353ebd3ab5787ae652941969d64559`).
- Evidence: `codebase/Evaluation/revision_audit/implementation_round_validation.json`
  records syntax/archive checks, source counts, the 60-case FEVER scorer parity,
  48 compiled development rows and 28 figure/table accuracy-interval matches.
- Decision: Report implemented and validated engineering separately from
  uncompleted independent reviews, final benchmark runs and responsive repair
  research. No claim that journal acceptance, final factual accuracy gains or
  a public reproducibility release has been achieved.
- Approval: Local source staging and verification under delegated ownership.
- Status: This engineering milestone complete. Scientific revision remains open;
  current remaining work and exact run commands are in Evaluation status/README.

## D051 — Separate factual support, responsiveness and benchmark-label issues

- Recorded: 2026-12-13.
- Source-backed judgments are provisional and retain unresolved clauses rather
  than forcing binary truth labels. The experiment reference remains 2026-11-23;
  source access is dated 2026-12-13. Obama answers referring to 2023 are historical,
  not automatically arithmetic errors; the birthday matters within the year.
- Aargau State Archives reports an insufficient French mark despite Einstein's
  overall Matura success. Therefore blanket no-subject-failure answers need a
  qualification. Admission-test failure, school grades and failing mathematics
  are separate claims. The meaning of “flunk” remains an author judgment.
- Heart/American and Buffalo Sabres/Sabres pairs show semantic equivalence despite
  opposite published labels. Flag them without overwriting benchmark labels.
  Buffalo answers also have a temporal limitation; the current December 2026
  team was not established by this review.
- Preserve ambiguity in Mellila/Melilla, Benjamin/Benji, the malformed Keitel
  question, Kosaka's fictional persona framing, Harnick's additional lyrics,
  and Willunga census geography. Do not use these cases to inflate accuracy.
- Refusals are non-answers, not successful corrections. Long quotations or
  background passages receive support only for clauses actually checked.

## D052 — Deliver pilot source-validation packet for author review

- Recorded: 2026-12-13; source-validation batch complete with explicit unresolved
  items awaiting author review. This is not completion of human adjudication.
- Coverage: 17 complete answer files, 34 original/final pairs, 68 answer
  occurrences mapped to 18 unique question/answer texts; 26 additional transfer
  items (six FEVER, twenty HaluEval); 44 review cards, 25 source records.
- Artifacts: codebase/Evaluation/revision_audit/source_validation_20261213/
  contains findings, source registry, immutable input SHA-256 manifest, private
  occurrence key, blank author-review JSON/HTML and packet-generation script.
  PDFs are in output/pdf/. Model/method identities are hidden in presentation
  copies; provenance explicitly retains AI-assisted judgments and prior exposure.
- Verification: all 44 cards present, all 68 occurrences mapped, source IDs
  resolve, author fields blank, input hashes unchanged. Both PDFs rendered and
  all pages visually inspected in contact sheets (48 findings; 45 blank review).
- No new inference, paid API use, algorithm changes, gold-label edits, revised
  accuracy estimates, manuscript edits or claimed independent human agreement.
- Source register records URLs and bounded observations, not archived full-page
  evidence. Some institutional records were available through search indexing;
  source completeness and unresolved historical details remain stated limits.
- Author next step: review judgments and unresolved cases; use the answer-only
  copy first if avoiding exposure to suggested findings is desired. Save/print
  HTML notes; they are not automatically persisted to the repository.

## D053 — Fix source-review defects before rerunning development pilots

- Recorded: 2026-12-13; authorized by the author's request to fix code issues and
  rerun affected pilots. Keep original artifacts, labels and review judgments.
- Replace silent December-31 interpretation of year-only age statements with
  explicit possible-age intervals and review when underspecified. Reject birth
  dates inferred from unrelated biography dates; conflicting birth evidence
  requires review. Exact dates and birthday boundaries remain deterministic.
- Remove broad myth/negation support shortcuts; narrow evidence cannot establish
  broader any/all/every assertions without an explicit scope match. This guard
  is conservative, not a general semantic proof or an Einstein answer table.
- Remove raw-paragraph synthesis fallback. Without a validated proposal or an
  enabled deterministic correction, withhold the replacement. Allow dated age
  arithmetic for simple named-subject claims with reliable birth evidence.
- Expose abstention, repair candidate count, pending independent validation and
  unassessed responsiveness. No detector label is a successful-repair judgment.
- Propagate the reference date into generation, RAG, all factorized CoVe calls,
  and grounded verification. Future full runs use the same fixed date throughout.
- Rerun development verification/synthesis using saved inputs and pinned local
  NLI; rerun date-affected baselines with saved evidence, no new retrieval.
  Bounded hosted pilot calls are within the requested rerun scope; no Granite,
  held-out evaluation, source-review labels in prompts, or benchmark relabeling.

## D054 — Hosted reruns blocked by automatic approval; complete local work

- Recorded: 2026-12-13. Automatic approval review rejected the proposed command
  enabling up to 32 hosted IBM WatsonX inference requests. Its stated reason was
  potential paid usage and external transmission of saved questions/evidence
  without explicit payload/destination and spending authorization. No hosted
  request was executed; the rejected command did not start.
- Continue with the same harness without --include-hosted. Hub networking is
  disabled for pinned local NLI. Do not bypass the rejection with indirect calls.
- Prepare a concrete hosted request specification for author approval:
  revision_audit/source_validation_fixes_20261213/hosted_rerun_request.json.
  It names IBM us-south, Llama/Mistral, the public pilot payload, and a maximum
  32-request breakdown (20 baselines, six verification, six proposal/check).
  Request count is not a verified dollar-price guarantee.
- This approval requirement came from automatic review, not a scientific need to
  repeat confirmation of the author's general ownership/rerun authorization.

## D055 — Final local fixes and rerun results, with coverage limits

- Recorded: 2026-12-13. Active output is
  codebase/Evaluation/experiments/source_validation_fixes_20261213_v4/.
  Earlier v1–v3 are marked superseded, retained for audit. Fixes during iteration
  included a grounded-output filename collision, absent historical method counts
  represented as null rather than zero, exact ISO/date parsing, subject-bound
  birth evidence, and withholding a historical age for a current-age question.
- Tests: 83 passed, zero failed. Regression cases cover ambiguous year ages,
  birthday boundaries, irrelevant/conflicting/other-person birth dates, wrong
  claimed birth dates, full and ISO reference dates, scope overreach, paragraph
  withholding, explicit abstention, historical/current question mismatch and
  reference-date propagation without leaking drafts into CoVe checks.
- Rerun: nine local NLI/synthesis configurations (18 answer occurrences), six
  FEVER claims, twenty HaluEval answers; synthesis only on both saved grounded
  verifier files (four records). Pinned NLI executed locally on CPU; old questions,
  raw generations, supplied/retrieved evidence and benchmark labels preserved.
- Four occurrences of the same Llama age claim changed from supported to review
  because year-only dating is underspecified. These are repeated configurations,
  not four independent improvements. All 18 local answer occurrences abstained;
  there were zero repair candidates. Remaining coverage is a research limitation,
  not a successful correction result. Saved grounded verdicts are not fresh calls.
- Existing full/no-rules/NLI-only transfer label agreement did not improve:
  full FEVER 2/6, full HaluEval 9/20, NLI-only FEVER 2/6 and HaluEval 12/20.
  Gated/contextual methods produce 3/6 and 10/20; those methods were absent from
  the historical pilot predictions, so no before/after gain is asserted.
  These are published-label agreement counts, not adjudicated factual accuracy.
- Final run inputs, frozen/current source hashes, and all original source-review
  input hashes verified unchanged. No paid/model API requests, fresh retrieval,
  new raw generations, held-out evaluation, label edits or manuscript changes.
- Source-review benchmark disputes remain a separate pending-author flag file;
  none is fed into inference as gold. Detailed checks, test output, summary and
  hosted approval specification are in revision_audit/source_validation_fixes_20261213/.

## D056 — Author explicitly authorizes capped IBM hosted rerun

- Recorded: 2026-12-13. The author explicitly approved up to 32 IBM WatsonX calls
  using saved pilot questions, drafts and evidence on the US South endpoint,
  including potential charges to the configured IBM account. This resolves D054.
- Use a fresh hosted-only run; preserve the completed local v4 run and all older
  outputs. Keep experiment reference date 2026-11-23. No new retrieval, Granite,
  held-out data, source-review judgments or benchmark gold in model prompts.
- Enforce a durable global 32-attempt reservation before inference, plus stage
  caps: RAG 4, CoVe 16, grounded verification 6, repair proposal/check 6. Failed
  attempts consume reservations. No automatic retry, extra-budget reallocation
  or resume. Enforce the exact approved US South endpoint and model identities.
- Grounded verification covers both saved generators' evidence files using the
  existing Llama verifier, within its six-call allocation. Repair uses the saved
  local v4 verification records. Save partial CoVe traces if a stage fails.
- The request ledger records model, stage, timestamps, request hash, usage and
  failures without credentials. Preserve source snapshot and input hashes.

## D057 — Hosted run blocked by IBM account authentication; no valid new results

- Recorded: 2026-12-13. Attempted the explicitly approved hosted run in
  codebase/Evaluation/experiments/source_validation_hosted_20261213_v1/.
- IBM IAM returned HTTP 400, code BXNIM0434E: “Cannot log in to the account
  because it is blocked.” A sanitized authentication diagnostic confirmed this;
  a read-only catalog diagnostic also failed before reaching the model catalog.
  This is an IBM account block, not a research outcome or an approval rejection.
- Eleven durable inference-attempt reservations were consumed conservatively:
  RAG two, CoVe two, grounded verification five, repair two. All failed during
  IAM authentication before the chat/generation POST. Zero model-inference
  requests reached execution, zero model responses, zero reported model tokens.
  Billing invoices were not checked; no billed-dollar claim is made.
- No valid new experiment results. Empty baseline files and review/withholding
  artifacts from technical failures must not be scored as model abstentions,
  detector predictions or repair successes. Existing local v4 and historical
  results remain the valid records; all saved input hashes verified unchanged.
- Source snapshot and global ledger are preserved. Added SCIENTIFIC_VALIDITY.json
  to the failed run, and hosted_rerun_results.json to the revision audit folder.
  The earlier request specification now records explicit approval and this block.
- After diagnosis, no further provider requests. Added IAM fail-fast handling to
  the runner for future use: an authentication failure disables subsequent calls,
  and run status distinguishes authentication/request failures from completion.
  The archived v1 source remains the exact code used for this attempt.
- Author action: resolve the IBM account block. Approval already given persists;
  a continuation must count the eleven prior reservations and use at most the
  remaining 21 under this authorization. Do not start a fresh 32-call allowance.

## D056 — Skip pending hosted trials; plot completed experiments only

- Recorded: 2026-12-13. Author instructed us to skip the previously proposed
  hosted reruns and generate plots excluding those trials. No further hosted
  approval request or inference is needed for this plotting task.
- Interpretation: exclude the unrun/incomplete date-conditioned RAG/CoVe and
  grounded-verification/repair reruns discussed in D054. Retain completed
  historical development experiments; the instruction does not discard those
  existing hosted results merely because their original computation was hosted.
- Plot source allowlist: the two completed 40-question/80-answer HaluEval
  development samples, the completed matched NLI-capacity comparison, and the
  final local-only source-validation rerun v4 as a separate coverage diagnostic.
  No pending hosted-trial directory is read by the plotting command.
- Regenerate in Docs/revision_results_20261213_completed_only/; retain old figures.
  Export PNG, PDF and SVG, combined PDF and source hashes/values in plot_data.json.
  Put the exclusion note in metadata and relevant figure notes. Local coverage
  is shown separately from detection accuracy: 18 occurrences, nine shared-input
  configurations, two questions, all abstentions, zero repair candidates.
- Benchmark labels remain unchanged. Historical detection charts are descriptive
  published-label results, not independent factual validation or correction
  accuracy. No model inference, paid calls or new experiment results are implied.
- Completion: six figure sets generated and visually inspected; six-page PDF
  verified, every plotted input hash rechecked, and skipped hosted-run directories
  confirmed absent from inputs. Validation saved beside the plots.

## D057 — Author closes evaluation; retire temporary review workflow

- Recorded: 2026-12-13. Author states that the plots and evaluation answers have
  been reviewed, closes this workstream, and requests removal of the AI checker
  and author evaluation from GitHub everywhere.
- GitHub inspection: the sole branch main is at
  1356762e79b13f502cd84406427ce1f4ee596b61. Its complete 127-entry tree contains
  none of the local review/checker artifacts. These files were never staged or
  committed locally. No history rewrite or deletion of experimental results is
  necessary to remove this workflow from the current GitHub repository.
- Retire temporary review/annotation exporters, scorers, agreement and adjudicated
  report tools, their dedicated tests, review sheets/keys, AI source-review
  packets and their builder. Remove active handoff instructions. Preserve the
  transfer-preparation regression test and all core inference/benchmark tools.
- Archive originals with verified SHA-256 inventory outside the repository:
  /Users/visheshgoyal/RealityCheck-review-archive/20261213/.
  Preserve the historical Decisions log and scientific result provenance. Do not
  strip AI-assisted provenance from archived judgments or recast author review
  as independent multi-reviewer adjudication. Core fact-checking model backends
  are part of RealityCheck and are not the temporary evaluation checker.
- Add root ignore rules to prevent retired materials from future uploads. Publish
  only those focused rules to GitHub; do not push the unrelated, extensive local
  research changes as part of this cleanup. Existing outputs/labels/plots remain.
- Completion: 56 archived review files verified against original SHA-256 values;
  all 73 remaining tests pass. No retired module imports or active workflow
  commands remain in the evaluation source/tests/README. Git ignore checks pass.
- GitHub commit: 8b692ee686f6438ccc5f67a17f361f5fe0bcc772 on main adds only the
  focused root .gitignore. Remote content verified after publication. No local
  research changes, results, review judgments or archive files were pushed.
  Local main is intentionally not reset/rebased while it contains unrelated work.

## D058 — Review PLOS conversion against comments and completed evidence

- Recorded: 2026-12-13. Author requested a manuscript review and list of needed
  changes, not manuscript editing or reopening the closed evaluation workstream.
- Reviewed the 11-page reviewer PDF, complete PLOS LaTeX source, 11-entry
  bibliography, five bundled figures, completed-only plot data, final local
  source-validation rerun summary and historical CSV audit. Checked current PLOS
  LaTeX/submission/code-sharing guidance and current public GitHub tree.
- Deliverable: Docs/manuscript_revision_review_20261213.md; source hashes and
  coverage checks in Docs/manuscript_revision_review_20261213_inputs.json.
  Maps all eleven R1 major points, all nine R2 points and editorial requirements.
- Main revision decision: distinguish supplied-context detection development
  results from end-to-end correction. Original three-model accuracy, correction,
  overcorrection, verdict/retrieval distributions and monotonic ablation claims
  require replacement/removal unless backed by their actual source data. Do not
  present the 80% HaluEval detector agreement as corrected-answer accuracy.
- State unresolved empirical requests explicitly: small FEVER pilot, absent live
  WikiChat comparison, no new independent correction-success metric, limited
  local-model smoke and no confirmatory held-out/repeated-generation evidence.
  Author closure/review is not retroactive independent inter-rater adjudication.
- Distinguish conversion progress from remaining issues: no visible Author Summary
  placeholder, but missing availability statement, roughly 317-word abstract,
  duplicate figure label, undefined distribution reference and obsolete figures.
  pdflatex is unavailable; no newly compiled manuscript PDF or page-9 fix certified.
- Current GitHub main 9557057166877dbb1e4b777b1cba11791b8b3732 does contain newer
  plots/results and code. Update the availability assessment; do not repeat the
  earlier snapshot's statement that those artifacts were not public. Complete
  archival/licensing/reproduction claims still need verification.
- No manuscript text, bibliography, result data, model calls or evaluation
  workflow changed. Skipped/incomplete hosted trials remain excluded.

## D059 — Rewrite PLOS manuscript around completed evidence

- Recorded: 2026-12-13. Author authorized a manuscript rewrite using natural,
  precise, evidence-supported writing, with no invented citations/results and
  necessary attribution/disclosures preserved. Evaluation remains closed.
- Preserve the pre-rewrite manuscript, bibliography and original figures at
  /Users/visheshgoyal/RealityCheck-manuscript-backup/20261213/original/.
- Reframe the title/contribution as evidence-grounded factual verification and
  conservative synthesis. Replace original unsupported three-model improvement,
  correction-success, overcorrection, retrieval and monotonic ablation claims.
  Retain adverse historical proxy diagnostics, local abstentions and remaining
  empirical limits; do not describe author closure as completed gold annotation.
- Use completed HaluEval detection comparisons with their question-cluster
  intervals. Separate model verification from generation, development from
  confirmatory testing, supplied knowledge from retrieval, and actual hosted
  requests from hypothetical replay. Exclude skipped/incomplete hosted trials.
- Rewrite methods against code/manifests, add synthesis pseudocode and action
  table, correct six-phase numbering, and supply prompts/configurations and
  machine-readable prediction IDs/labels in supporting material.
- Verify bibliography records against ACL Anthology, arXiv and publisher DOI
  metadata. Replace unverified/inappropriate legacy entries; cite 31 relevant
  records, without adding references solely to pad a count.
- Rebuild manuscript figures from saved data using Matplotlib, with Arial text
  and separate RGB LZW TIFF/EPS exports. Preserve source figure code. Keep a
  captions-only submission source and a separately illustrated review source.
- Use bundled Tectonic for LaTeX compilation. The initial template's unconditional
  microtype DisableLigatures command is incompatible with XeTeX; condition it on
  engine while preserving the package. Initial failed builds are not final checks.
- Preserve AI assistance disclosure and describe actual validation; do not claim
  that AI-assisted checking was independent human evaluation. Funding, competing
  interests, individual CRediT roles and a release licence are not invented.
- No inference experiments, benchmark labels or manuscript submission/publishing
  action are authorized or performed as part of this writing task.
- Completion: RLC_PLOS.tex rewritten and compiled to a 17-page captions-only
  submission PDF; an 18-page illustrated reading copy is separate. S1 Appendix
  (three pages), S1 Table (one page), three supporting figures and S1 Data are
  prepared. All 39 pages across the four rebuilt text PDFs were rendered and
  visually inspected; the quantitative table page was also inspected full-size.
- Final bibliography: 32 cited, verified records. KGR was retained with corrected
  publisher-verified author metadata rather than its inaccurate original record.
  The final abstract is 235 whitespace-delimited words. No undefined citations,
  duplicate/unresolved labels, missing glyphs or overfull text boxes remain in
  the final manuscript/appendix build logs. The benign epstopdf XeTeX driver
  warning does not affect the PDF-based illustrated build.
- Recomputed all 24 main-table agreement values from saved item predictions;
  verified original plotting input hashes unchanged. Main figures are Arial,
  300-dpi RGB LZW TIFFs, within PLOS dimensions/file-size limits, with vector
  alternatives. No experiment or benchmark label changed.
- Deliverable archive: Docs/RealityCheck_PLOS_Resubmission_20261213.zip; explicit
  27-file allowlist, CRC and per-file SHA-256 checked. Validation, bibliography
  provenance and package manifest are in RealityCheck_PLOS_Converted/.
- Included an honest draft response to all reviewer points and an author-only
  confirmation list for funding, competing interests, CRediT/coauthor approval
  and code licence/release details. These facts could not be inferred and were
  not fabricated. This preparation is not an unconditional submission-readiness
  certification or a claim that missing empirical reviewer requests were met.
- No journal submission or GitHub publication was performed by this task.
