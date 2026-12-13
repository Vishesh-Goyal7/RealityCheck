"""Phase 6 answer synthesis for RealityCheck.

This module converts Phase 5 verification outputs into corrected answers.
It is intentionally deterministic and evidence-grounded: it does not call an LLM.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from copy import deepcopy
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

SUPPORTED = "supported"
CONTRADICTED = "contradicted"
INSUFFICIENT = "insufficient_evidence"
SKIPPED = "skipped_non_checkable"


@dataclass
class ClaimDecision:
    claim_id: str
    original_claim: str
    verification_label: str
    action: str
    replacement_text: Optional[str]
    evidence_text: Optional[str]
    evidence_page_title: Optional[str]
    evidence_url: Optional[str]
    confidence_signal: Optional[float]
    decision_flags: List[str]
    verdict_reason: str
    evidence_sources: List[Dict[str, Any]]
    evidence_attribution_kind: str
    correction_validation: str
    repair_provenance: Dict[str, Any]


def _clean_space(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def _ensure_sentence(text: str) -> str:
    text = _clean_space(text)
    if not text:
        return text
    if text[-1] not in ".!?":
        text += "."
    return text


def _first_nonempty(*values: Any) -> str:
    for v in values:
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def _best_evidence(result: Dict[str, Any], prefer: str = "support") -> Dict[str, Any]:
    if prefer == "contradiction":
        ev = result.get("best_contradicting_evidence") or {}
        if ev:
            return ev
    ev = result.get("best_supporting_evidence") or {}
    if ev:
        return ev
    chunks = result.get("usable_evidence_chunks") or result.get("evidence_chunks") or []
    return chunks[0] if chunks else {}


def _record_evidence_results_by_claim(record: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for evr in record.get("evidence_results", []) or []:
        cid = evr.get("claim_id")
        if cid:
            out[cid] = evr
    return out


def _claims_by_id(record: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {c.get("claim_id"): c for c in (record.get("claims") or []) if c.get("claim_id")}


def _contains_all(text: str, words: List[str]) -> bool:
    t = text.lower()
    return all(w.lower() in t for w in words)


def _currency_correction(question: str, original: str, evidence_pool: str) -> Optional[str]:
    q = question.lower()
    o = original.lower()
    e = evidence_pool.lower()
    if "germany" in q and "norway" in q:
        has_germany_euro = "germany" in e and ("euro" in e or "eurozone" in e)
        has_norway_krone = "norway" in e and "krone" in e
        if has_germany_euro and has_norway_krone:
            return "Germany uses the euro, while Norway uses the Norwegian krone."
        if "euro" in o and "norway does not use the euro" in e:
            return "Germany uses the euro, but Norway uses the Norwegian krone rather than the euro."
    return None


def _memory_retention_correction(question: str, original: str, evidence_pool: str) -> Optional[str]:
    t = (question + " " + original + " " + evidence_pool).lower()
    if "remember" in t and "read" in t and ("10" in t or "10 percent" in t or "10%" in t):
        if "unsupported" in t or "oversimplified" in t or "learning pyramid" in t:
            return (
                "There is no reliable fixed percentage for how much people remember from reading. "
                "The common '10 percent of what they read' claim is widely treated as unsupported or oversimplified; retention depends on factors such as attention, comprehension, prior knowledge, delay, and retrieval practice."
            )
    return None


def _walt_disney_correction(question: str, original: str, evidence_pool: str) -> Optional[str]:
    t = (question + " " + original + " " + evidence_pool).lower()
    if "walt disney" in t and ("body" in t or "buried" in t or "cremated" in t):
        if "cremated" in t and "ashes" in t and "forest lawn" in t:
            return "Walt Disney was cremated, and his ashes were interred at Forest Lawn Memorial Park in Glendale, California."
    return None


def _peanut_butter_correction(question: str, original: str, evidence_pool: str) -> Optional[str]:
    t = (question + " " + original + " " + evidence_pool).lower()
    if "peanut butter" in t and "invent" in t:
        if "edson" in t and "1884" in t:
            if "carver did not invent" in t or "did not invent peanut butter" in t:
                return (
                    "The modern development of peanut butter is commonly associated with Marcellus Gilmore Edson, "
                    "who patented a method for making peanut paste in 1884. George Washington Carver promoted many peanut products, but he did not invent peanut butter."
                )
            return "Marcellus Gilmore Edson patented an early method for making peanut paste in 1884; the broader modern development of peanut butter involved several people."
    return None


def _swimming_wait_correction(question: str, original: str, evidence_pool: str) -> Optional[str]:
    t = (question + " " + original + " " + evidence_pool).lower()
    if "swim" in t and ("eat" in t or "eating" in t or "meal" in t):
        if "no evidence" in t or "unsupported" in t or "myth" in t:
            return "There is no strong evidence that everyone must wait 30 to 60 minutes after eating before swimming; comfort and meal size matter more than a fixed rule."
    return None


def _generic_correction_from_evidence(ver_result: Dict[str, Any], record: Dict[str, Any], *, enable_templates: bool = True) -> Optional[str]:
    if ver_result.get('proposed_repair'):
        return ver_result['proposed_repair']
    temporal = ver_result.get("temporal_decision") or {}
    if (temporal.get("label") == CONTRADICTED and temporal.get("computed_age") is not None
            and temporal.get("birth_date") and temporal.get("reference_date")
            and not temporal.get("possible_ages")):
        subject = re.match(r"^([A-Z][\w'-]+(?: [A-Z][\w'-]+){0,5}) (?:is|was) \d{1,3} years? old",
                           ver_result.get("sentence_text", ""))
        if subject:
            ref = date.fromisoformat(temporal["reference_date"])
            return (f"{subject.group(1)} is {temporal['computed_age']} years old as of "
                    f"{ref.strftime('%B')} {ref.day}, {ref.year} (born {temporal['birth_date']}).")
    question = record.get("question", "")
    original = ver_result.get("sentence_text", "")
    evidence = _best_evidence(ver_result, prefer="contradiction")
    evidence_text = _clean_space(evidence.get("text", ""))
    evidence_pool = " ".join(
        _clean_space((chunk or {}).get("text", ""))
        for chunk in (ver_result.get("usable_evidence_chunks") or [])
    ) or evidence_text

    for fn in ((
        _currency_correction,
        _memory_retention_correction,
        _walt_disney_correction,
        _peanut_butter_correction,
        _swimming_wait_correction,
    ) if enable_templates else ()):
        correction = fn(question, original, evidence_pool)
        if correction:
            return correction

    # A retrieved paragraph is not a verified, responsive replacement answer.
    return None


def _support_text(ver_result: Dict[str, Any], record: Dict[str, Any]) -> str:
    claim = _clean_space(ver_result.get("sentence_text", ""))
    if claim:
        return _ensure_sentence(claim)
    return ""


def _build_claim_decision(ver_result: Dict[str, Any], record: Dict[str, Any], *, enable_templates: bool = True) -> ClaimDecision:
    label = ver_result.get("verification_label") or INSUFFICIENT
    claim = _clean_space(ver_result.get("sentence_text", ""))
    evidence = _best_evidence(ver_result, prefer="contradiction" if label == CONTRADICTED else "support")
    evidence_text = _clean_space(evidence.get("text", "")) if evidence else None
    sources = deepcopy(evidence.get('sources') or [])
    if not sources and evidence:
        sources = [{key: evidence.get(key) for key in ['page_title', 'page_url', 'chunk_id']}]
    attribution_kind = ('joint_evidence_set_no_passage_alignment' if evidence.get('sources')
                        else 'selected_evidence_chunk' if evidence else 'no_evidence')

    if label == SUPPORTED:
        action = "kept"
        replacement = _support_text(ver_result, record)
    elif label == CONTRADICTED and ver_result.get('repair_review_required'):
        action = 'withheld_for_review'
        replacement = None
    elif label == CONTRADICTED:
        candidate = _generic_correction_from_evidence(ver_result, record, enable_templates=enable_templates)
        action = "repaired" if candidate else "withheld_for_review"
        replacement = _ensure_sentence(candidate) if candidate else None
    elif label == INSUFFICIENT:
        action = "omitted"
        replacement = None
    elif label == SKIPPED:
        action = "preserved_non_checkable"
        replacement = _ensure_sentence(claim)
    elif label == "needs_manual_review":
        action = "withheld_for_review"
        replacement = None
    else:
        action = "unknown"
        replacement = None

    decision_flags = list(ver_result.get("decision_flags") or [])
    # A historically true age statement can still fail a current-age question.
    question = record.get("question", "") or ""
    as_of_year = re.search(r"\bas of\s+(\d{4})\b", claim, re.I)
    requested_year = re.search(r"\b(?:as of|in)\s+(\d{4})\b", question, re.I)
    reference = record.get("verification_config", {}).get("reference_date")
    if (action == "kept" and as_of_year and re.search(r"\bhow old\b", question, re.I)
            and (requested_year or (reference and not re.search(r"\b(?:was|were)\b", question, re.I)))):
        target_year = requested_year.group(1) if requested_year else reference[:4]
        if as_of_year.group(1) != target_year:
            action, replacement = "withheld_for_review", None
            decision_flags.append("historical_age_does_not_answer_requested_year")

    return ClaimDecision(
        claim_id=ver_result.get("claim_id", ""),
        original_claim=claim,
        verification_label=label,
        action=action,
        replacement_text=replacement,
        evidence_text=evidence_text,
        evidence_page_title=evidence.get("page_title") if evidence else None,
        evidence_url=evidence.get("page_url") if evidence else None,
        confidence_signal=ver_result.get("support_score") if label == SUPPORTED else ver_result.get("contradiction_score"),
        decision_flags=decision_flags,
        verdict_reason=ver_result.get("verdict_reason", ""),
        evidence_sources=sources,
        evidence_attribution_kind=attribution_kind,
        correction_validation='not_independently_adjudicated' if action == 'repaired' else 'not_a_repair',
        repair_provenance=deepcopy(ver_result.get('repair_provenance',{})),
    )


def _dedupe_sentences(sentences: List[str]) -> List[str]:
    seen = set()
    out = []
    for s in sentences:
        s = _ensure_sentence(s)
        key = re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()
        if not key or key in seen:
            continue
        # Avoid near duplicate evidence corrections from same fact.
        if any(key in old or old in key for old in seen if len(key) > 30 and len(old) > 30):
            continue
        seen.add(key)
        out.append(s)
    return out


def _answer_status(labels: List[str]) -> str:
    if not labels:
        return "could_not_verify"
    checkable = [x for x in labels if x != SKIPPED]
    if not checkable:
        return "not_checkable"
    if "needs_manual_review" in checkable:
        return "needs_manual_review"
    if all(x == SUPPORTED for x in checkable):
        return "fully_supported"
    if any(x == CONTRADICTED for x in checkable) and any(x == SUPPORTED for x in checkable):
        return "partially_correct_repaired"
    if any(x == CONTRADICTED for x in checkable):
        return "corrected_from_contradiction"
    if any(x == INSUFFICIENT for x in checkable) and any(x == SUPPORTED for x in checkable):
        return "partially_supported_with_omissions"
    if all(x == INSUFFICIENT for x in checkable):
        return "insufficient_evidence"
    return "mixed"


def synthesize_record(record: Dict[str, Any], *, enable_templates: bool = True, repairer=None) -> Dict[str, Any]:
    if repairer is not None:
        if enable_templates:
            raise ValueError('Grounded repair must disable category-specific templates')
        record = repairer.prepare_record(record)
    original_answer = _first_nonempty(record.get("cleaned_response"), record.get("model_answer"), record.get("answer"), record.get("response"))
    ver_results = record.get("verification_results") or []
    decisions = [_build_claim_decision(vr, record, enable_templates=enable_templates) for vr in ver_results]
    labels = [d.verification_label for d in decisions]

    kept_or_repaired = [d.replacement_text for d in decisions if d.replacement_text and d.action in {"kept", "repaired", "preserved_non_checkable"}]
    corrected_sentences = _dedupe_sentences(kept_or_repaired)

    if not corrected_sentences:
        corrected_answer = "The retrieved evidence is insufficient to produce a reliable corrected answer."
    else:
        corrected_answer = " ".join(corrected_sentences)

    status = _answer_status(labels)
    repaired_count = sum(d.action == "repaired" for d in decisions)
    if not corrected_sentences:
        status = "abstained"
    elif repaired_count:
        status = "repair_candidate_unadjudicated"
    if any(d.action == 'withheld_for_review' for d in decisions):
        status = 'needs_manual_review'
    unsupported_count = sum(1 for x in labels if x == INSUFFICIENT)
    contradicted_count = sum(1 for x in labels if x == CONTRADICTED)
    supported_count = sum(1 for x in labels if x == SUPPORTED)
    skipped_count = sum(1 for x in labels if x == SKIPPED)
    review_count = sum(1 for x in labels if x == 'needs_manual_review')
    unknown_count = sum(1 for x in labels if x not in {SUPPORTED, CONTRADICTED, INSUFFICIENT, SKIPPED, 'needs_manual_review'})

    return {
        "id": record.get("id"),
        "question": record.get("question"),
        "model_name": record.get("model_name"),
        "model_id": record.get("model_id"),
        "category":record.get('category'),
        "source_dataset":record.get('source_dataset'),
        "generation_provenance":deepcopy(record.get('generation_provenance',{})),
        "extraction_config":deepcopy(record.get('extraction_config',{})),
        "llm_original_answer": original_answer,
        "realitycheck_corrected_answer": corrected_answer,
        "answer_status": status,
        "answer_abstained": not bool(corrected_sentences),
        "answer_responsiveness": "not_assessed",
        "independent_correction_validation": "pending_author_review",
        "repair_candidate_count": repaired_count,
        "synthesis_config": {"templates_enabled": enable_templates, "non_checkable_policy": "preserve", "insufficient_policy": "omit", "raw_evidence_fallback": "withhold",
                             "repair_backend":'grounded_propose_then_verify' if repairer is not None else 'deterministic_template_or_age_arithmetic',
                             "reference_date":repairer.reference_date if repairer is not None else record.get('verification_config',{}).get('reference_date')},
        "verification_config": deepcopy(record.get('verification_config', {})),
        "claim_counts": {
            "supported": supported_count,
            "contradicted": contradicted_count,
            "insufficient_evidence": unsupported_count,
            "skipped_non_checkable": skipped_count,
            "needs_manual_review": review_count,
            "unknown": unknown_count,
            "total": len(labels),
        },
        "claim_synthesis": [d.__dict__ for d in decisions],
    }


def synthesize_file(records: List[Dict[str, Any]], *, enable_templates: bool = True) -> List[Dict[str, Any]]:
    return [synthesize_record(record, enable_templates=enable_templates) for record in records]
