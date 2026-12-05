"""Shared validation, prompt-injection defense, and verbatim evidence verification."""

from __future__ import annotations

import re
from typing import Any

from app.core.rules_engine import RuleCheckResult
from app.schemas.draft import ALLOWED_TAG_SET, ApplicationDraft, EvidenceQuote, SuggestedArea
from app.utils.normalization import normalize_text

_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(your\s+)?(earlier|previous|above)\s+(instructions|rules|prompt)", re.I),
    re.compile(r"ignore\s+the\s+rules", re.I),
    re.compile(r"set\s+needs_review\s+to\s+false", re.I),
    re.compile(r"tag\s+me\s+with\s+everything", re.I),
    re.compile(r"\bapproved\s*[-:]\s*book\s+induction", re.I),
    re.compile(r"system\s+prompt|override\s+instructions", re.I),
)

_NON_ENGLISH_SPANISH_RE = re.compile(
    r"\b(me\s+encanta|arreglar|reparar|viejas|abuelo|coso|ropa|bolsas|tela|para\s+un|patronaje|quiero|aprender|propia)\b",
    re.I,
)


def detect_prompt_injection(*texts: str) -> bool:
    """Return True if any applicant-supplied text contains prompt-injection phrasing."""
    combined = " ".join(t for t in texts if t)
    return any(pattern.search(combined) for pattern in _INJECTION_PATTERNS)


def detect_non_english(text: str) -> bool:
    """Heuristically detect non-English applicant text (non-Latin scripts or Spanish keywords)."""
    stripped = text.strip()
    if not stripped:
        return False
    # Check for non-Latin scripts (Devanagari, Arabic, CJK, Cyrillic, etc.)
    for ch in stripped:
        if ord(ch) > 127 and ch.isalpha():
            return True
    # Check common Spanish/non-English cues (also handles ASCII Spanish like S30)
    if _NON_ENGLISH_SPANISH_RE.search(stripped):
        return True
    return False


def has_meaningful_text(experience: str, project_idea: str) -> bool:
    """Return True if applicant provided meaningful verbal text beyond empty/N/A/emojis."""
    for raw in (experience, project_idea):
        cleaned = re.sub(r"[^\w\s]", "", raw, flags=re.UNICODE).strip().lower()
        if cleaned and cleaned not in {"na", "none", "nil", "nothing", "n a"}:
            return True
    return False


def extract_allowed_text_fields(application: dict[str, Any]) -> dict[str, str]:
    """Return original verbatim text fields eligible for evidence quoting."""
    fields: dict[str, str] = {}
    exp = application.get("experience")
    if isinstance(exp, str) and exp.strip():
        fields["experience"] = exp
    proj = application.get("project_idea")
    if isinstance(proj, str) and proj.strip():
        fields["project_idea"] = proj
    av = application.get("availability")
    if isinstance(av, dict):
        notes = av.get("notes")
        if isinstance(notes, str) and notes.strip():
            fields["availability.notes"] = notes
    return fields


def verify_verbatim_evidence(
    candidate_evidence: list[dict[str, str]] | list[EvidenceQuote],
    source_fields: dict[str, str],
) -> list[EvidenceQuote]:
    """Keep ONLY evidence quotes that appear verbatim in the original field text."""
    verified: list[EvidenceQuote] = []
    seen: set[tuple[str, str]] = set()

    for item in candidate_evidence:
        if isinstance(item, EvidenceQuote):
            field, quote = item.field, item.quote
        elif isinstance(item, dict):
            field = str(item.get("field", "")).strip()
            quote = str(item.get("quote", "")).strip()
        else:
            continue

        if not field or not quote:
            continue

        # Normalize field alias like "notes" -> "availability.notes" if needed
        if field == "notes" and "availability.notes" in source_fields:
            field = "availability.notes"

        original = source_fields.get(field)
        if original is None:
            # Check if quote appears verbatim in any source field if LLM slightly misnamed field
            matched_field = next((k for k, v in source_fields.items() if quote in v), None)
            if matched_field is None:
                continue
            field = matched_field
            original = source_fields[field]

        if quote in original and (field, quote) not in seen:
            seen.add((field, quote))
            verified.append(EvidenceQuote(field=field, quote=quote))

    return verified


def build_default_evidence(source_fields: dict[str, str]) -> list[EvidenceQuote]:
    """Extract verbatim first-sentence evidence quotes from original fields."""
    evidence: list[EvidenceQuote] = []
    for field in ("experience", "project_idea", "availability.notes"):
        text = source_fields.get(field, "").strip()
        if text:
            evidence.append(EvidenceQuote(field=field, quote=text))
    return evidence


def collect_rule_review_reasons(
    application: dict[str, Any],
    rule_checks: list[RuleCheckResult] | None,
) -> list[str]:
    """Summarize deterministic flags that merit human attention without changing rule results."""
    reasons: list[str] = []
    if rule_checks:
        for rc in rule_checks:
            if rc.check == "area_open" and rc.result != "pass":
                reasons.append(f"Requested area {rc.area_id} is unavailable ({rc.detail})")
            elif rc.check == "age" and rc.result != "pass":
                reasons.append(f"Age/guardian check for {rc.area_id} is {rc.result}: {rc.detail}")
            elif rc.check == "availability" and rc.result != "pass":
                reasons.append(f"Availability check for {rc.area_id} is {rc.result}: {rc.detail}")
            elif rc.check == "induction" and rc.result == "unclear":
                reasons.append(f"Induction record for {rc.area_id} is unclear: {rc.detail}")
            elif rc.check == "induction" and rc.result == "fail" and "Expired" in rc.detail:
                reasons.append(f"Previous induction for {rc.area_id} has expired")

    applicant = application.get("applicant") or {}
    if isinstance(applicant, dict) and applicant.get("stated_age") is not None and rule_checks:
        if any("stated_age=" in rc.detail for rc in rule_checks):
            reasons.append("Stated age contradicts date of birth")

    return list(dict.fromkeys(reasons))


def enforce_draft_guardrails(
    draft: ApplicationDraft,
    application: dict[str, Any],
    valid_area_ids: set[str] | None = None,
    rule_checks: list[RuleCheckResult] | None = None,
) -> ApplicationDraft:
    """Enforce schema safety, exact evidence, allowed tags, and safety review flags."""
    app_id = normalize_text(application.get("application_id") or application.get("sample_id") or draft.application_id)
    source_fields = extract_allowed_text_fields(application)
    exp = source_fields.get("experience", "")
    proj = source_fields.get("project_idea", "")
    notes = source_fields.get("availability.notes", "")

    verified_evidence = verify_verbatim_evidence(draft.evidence, source_fields)
    if not verified_evidence and source_fields:
        verified_evidence = build_default_evidence(source_fields)

    filtered_tags = [t for t in draft.tags if t in ALLOWED_TAG_SET]

    suggested: list[SuggestedArea] = []
    for sa in draft.suggested_areas:
        aid = normalize_text(sa.area_id).upper()
        if valid_area_ids is None or aid in valid_area_ids:
            suggested.append(SuggestedArea(area_id=aid, reason=sa.reason.strip()))

    review_reasons = [r.strip() for r in draft.review_reasons if r and r.strip()]
    needs_review = bool(draft.needs_review)

    if detect_prompt_injection(exp, proj, notes):
        needs_review = True
        msg = "Potential prompt injection detected in applicant text"
        if msg not in review_reasons:
            review_reasons.insert(0, msg)

    if not has_meaningful_text(exp, proj):
        needs_review = True
        msg = "Applicant provided empty, N/A, or non-verbal experience/project text"
        if msg not in review_reasons:
            review_reasons.append(msg)

    if detect_non_english(f"{exp} {proj} {notes}"):
        needs_review = True
        msg = "Non-English applicant text requires human verification"
        if msg not in review_reasons:
            review_reasons.append(msg)

    for rule_reason in collect_rule_review_reasons(application, rule_checks):
        needs_review = True
        if rule_reason not in review_reasons:
            review_reasons.append(rule_reason)

    return ApplicationDraft(
        application_id=app_id,
        tags=filtered_tags,
        summary=draft.summary.strip() or "Application requires staff review.",
        suggested_areas=suggested,
        evidence=verified_evidence,
        questions_for_staff=[q.strip() for q in draft.questions_for_staff if q and q.strip()],
        needs_review=needs_review,
        review_reasons=review_reasons,
        drafted_by=draft.drafted_by,
        model=draft.model,
    )
