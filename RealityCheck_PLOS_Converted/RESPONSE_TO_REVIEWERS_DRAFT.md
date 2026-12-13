# Response to reviewers — draft for author approval

We thank the editor and reviewers for identifying problems in the original
submission. The revised manuscript replaces its broad correction-performance
claims with a task-specific development evaluation. It separates supplied-context
verification, open-retrieval pilots and conservative answer synthesis. Original
percentages that could not be justified from the underlying records have been
removed rather than carried into the revised tables. The adverse historical
reference-proxy audit and local abstention outcomes are now reported explicitly.

The following responses describe the revised text and completed evidence. They do
not claim that an unperformed experiment has been supplied. Add final PDF page/line
references after the authors approve the text and the resubmission is frozen.

## Editorial requests

The manuscript uses the PLOS template and numbered bibliography. The main upload
contains captions rather than embedded figures; a separate illustrated copy is
provided for author reading. Separate figure files and Supporting Information
with captions after the references are prepared. The availability section links
the public repository and identifies result paths and source-version records.
Funding, competing interests and contributor roles require confirmation in the
submission fields; no declarations have been inferred on the authors' behalf.
Suggested references have been assessed for relevance and the related-work
coverage expanded using verified publication metadata.

## Reviewer 1

1. **Draft content and placeholders.** The abstract, introduction, methods,
   results and conclusion have been rewritten. Placeholder content is removed;
   the PLOS ONE manuscript omits an Author Summary. The former inconsistent
   availability language has been replaced. Figures, captions and cross-references
   have been rebuilt and the manuscript has been compiled and visually checked.
2. **Code and reproducibility.** The public repository is identified. S1 Appendix
   supplies configurations, prompts, phase boundaries, synthesis actions and
   reproduction paths; S1 Data supplies prediction labels/IDs and analyses.
   Frozen manifests distinguish executed code from later safeguards. An archival
   DOI and unrestricted access to hosted inference are not claimed.
3. **Benchmarks and contamination.** The manuscript discloses legacy category
   rules, curated seeds and source hints, and describes the revised seed-free
   runs. HaluEval supplied-context detection and a six-claim FEVER pilot are
   added, but we acknowledge that these do not establish robust end-to-end
   correction across two additional benchmarks. Claims are narrowed accordingly.
4. **Baselines.** Simple RAG and a factorized CoVe adaptation are described with
   their pilot scope and information boundaries. The live WikiChat comparison
   has not been completed and is not claimed. Internal verifier ablations are
   not presented as a substitute for that missing correction-system baseline.
5. **Metrics and sample sizes.** The revised definitions identify published
   benchmark labels, all denominators and the two abstention mappings. Generated
   claim labels are not inferred from TruthfulQA references. Unsupported claim
   accuracy, correction-success and damaging-overcorrection estimates are removed.
6. **Statistics.** Tables report 95% question-cluster bootstrap intervals and
   paired differences with 10,000 resamples. Paired answers remain within their
   question clusters. The comparisons remain exploratory development estimates;
   repeated-generation variance and confirmatory significance are not claimed.
7. **Numerical inconsistencies.** The original main results and monotonic
   ablation table are replaced by verified task-specific results. Retrieval hit
   rates and synthesis percentages without supporting records are removed.
   S1 Data and plotting inputs make the reported denominators traceable.
8. **Synthesis specification.** The revised action table and pseudocode specify
   retention, omission, candidate eligibility, withholding, deduplication and
   abstention. Deterministic control flow is distinguished from factual validity
   and from optional hosted proposal/check calls. Raw passage extraction is no
   longer described as a verified repair.
9. **Model independence.** Exact model identifiers and the two-question local
   Qwen pipeline smoke are documented. This supports interface feasibility, not
   universal portability of performance. The broader claim has been removed.
10. **Related work.** The bibliography now includes 32 verified references and
    covers adaptive/corrective retrieval, RARR, WikiChat, CoVe, uncertainty,
    consistency evaluation and relevant benchmarks. No empirical superiority
    over untested methods is asserted.
11. **Overcorrection and risk.** The unsubstantiated 5–7% rates and safety claims
    are removed. The ethics discussion covers wrong rewrites, omissions,
    abstentions, source bias, temporal drift and user visibility. No clinical or
    legal acceptable-error threshold is invented.

The minor comments are addressed through proofreading, corrected figure labels,
readable task-specific tables, uncertainty reporting and a dedicated ethical and
deployment discussion. Final page-level validation is recorded separately.

## Reviewer 2

1. **Hallucination definition.** The introduction distinguishes factual
   correctness, consistency with supplied evidence and unsupported assertions.
   Scope is limited to factual short-answer verification.
2. **Dataset scope.** TruthfulQA pilots, HaluEval detection and FEVER transfer
   are separated. The paper no longer claims mitigation of hallucination in
   general or successful long-form correction.
3. **Category-specific rules.** Historical benchmark-specific mechanisms are
   disclosed. Revised rule-disabled, seed-free and gated/contextual variants
   are distinguished from the historical implementation. Their generalization
   limits remain explicit.
4. **Determinism.** Deterministic synthesis means explicit non-generative control
   flow. Temperature-zero hosted verification and optional repair are separately
   described and are not called deterministic factual oracles.
5. **Evaluation criteria.** The revision defines evidence faithfulness and
   published-label agreement separately from answer correctness, responsiveness
   and correction success. It does not use pipeline decisions as ground truth.
6. **Model/table/phase clarity.** Exact model IDs and experimental populations
   are provided. The architecture uses the six actual processing phases, and
   configuration comparisons are not described as one row per phase.
7. **Comparable methods.** Related work is expanded; implemented RAG/CoVe pilots
   and their limits are stated. Untested techniques are not assigned results.
8. **Generalization and clarity.** The paper reports the observed detection
   improvement, incomplete detection and local abstentions without extrapolating
   them to universal correction performance.
9. **Prompts, proofreading and closed models.** S1 Appendix supplies the prompts
   and configurations. No GPT/Claude comparison was completed; that absence is
   explicit rather than inferred from other model families. The revised language
   avoids the previous unsupported generalizations.
