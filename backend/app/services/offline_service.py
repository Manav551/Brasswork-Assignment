"""Deterministic offline draft generator (zero network calls, no API key)."""

from __future__ import annotations

import re
from typing import Any

from app.core.rules_engine import AreasCatalog, RuleCheckResult
from app.schemas.draft import ApplicationDraft, EvidenceQuote, SuggestedArea
from app.services.draft_guardrails import (
    build_default_evidence,
    collect_rule_review_reasons,
    detect_non_english,
    detect_prompt_injection,
    enforce_draft_guardrails,
    extract_allowed_text_fields,
    has_meaningful_text,
)
from app.utils.normalization import normalize_text

# Ordered keyword rules per allowed tag
_TAG_PATTERNS: dict[str, tuple[re.Pattern[str], ...]] = {
    "woodworking": (
        re.compile(r"\b(wood|woodshop|woodwork\w*|wooden|carpent\w*|timber|shelves|shelf|workbench|furniture|toy chest|picture frames?)\b", re.I),
    ),
    "electronics": (
        re.compile(r"\b(electronic\w*|solder\w*|arduino|circuit\w*|led|sensor\w*|battery|radios?|pcb|microcontroller\w*)\b", re.I),
        re.compile(r"(इलेक्ट्रॉनिक्स|सर्किट|एलईडी)"),
    ),
    "3d_printing": (
        re.compile(r"\b(3d[\s-]?print\w*|printers?|printing|cad|filament|pla|chess pieces|brackets)\b", re.I),
    ),
    "laser_cutting": (
        re.compile(r"\b(laser\s*cutter|laser|engrav\w*|acrylic|coasters?)\b", re.I),
    ),
    "textiles": (
        re.compile(r"\b(sew|sewing|knit\w*|embroider\w*|quilt\w*|fabric|cloth\w*|pattern cutting|textiles?|jacket|costumes?|t-shirts?)\b", re.I),
        re.compile(r"\b(coso|ropa|patronaje|tela)\b", re.I),
    ),
    "metalwork": (
        re.compile(r"\b(metal\w*|weld\w*|mig|tig|steel|fabrication|barbecue grill|bench\s*frame)\b", re.I),
    ),
    "software": (
        re.compile(r"\b(software|python|scripts?|code|coding|program\w*|dashboard|home-automation hub|firmware)\b", re.I),
    ),
    "repair": (
        re.compile(r"\b(repair\w*|fix|fixed|fixing|broken|appliances?|toaster)\b", re.I),
        re.compile(r"\b(reparar|arreglar)\b", re.I),
    ),
}

_TAG_TO_AREA: dict[str, str] = {
    "woodworking": "WOOD",
    "electronics": "ELEC",
    "3d_printing": "PRINT3D",
    "laser_cutting": "LASER",
    "textiles": "TEXT",
    "metalwork": "METAL",
}

_NEGATION_CLAUSE_RE = re.compile(
    r"\b(don'?t\s+want|do\s+not\s+want|not\s+interested|never\s+want|no\s+interest|is\s+my\s+day\s+job)\b",
    re.I,
)
_ONLY_WANT_RE = re.compile(r"\bonly\s+want\s+to\s+(.+)", re.I)
_HEALTH_OR_QUESTION_RE = re.compile(
    r"\b(asthma|allerg\w*|wheelchair|disabilit\w*|pregnant|pacemaker|dust\s+extraction|medical|medication|would\s+like\s+to\s+know)\b|\?",
    re.I,
)


def _extract_tags_from_text(experience: str, project_idea: str) -> list[str]:
    """Deterministically infer allowed tags while respecting negations and 'only want' clauses."""
    # Split experience and project idea into clauses so negations stay local
    clauses: list[str] = []
    for text in (experience, project_idea):
        if not text:
            continue
        for sentence in re.split(r"[.!?\n]+", text):
            sentence = sentence.strip()
            if not sentence:
                continue
            # If sentence has "only want to ...", prioritize that clause over prior background clause
            parts = re.split(r",|\bbut\b|\bso\b", sentence)
            for part in parts:
                p = part.strip()
                if not p:
                    continue
                if _NEGATION_CLAUSE_RE.search(p):
                    continue
                clauses.append(p)

    cleaned_text = " . ".join(clauses)
    matched: list[str] = []
    for tag, patterns in _TAG_PATTERNS.items():
        if any(pat.search(cleaned_text) for pat in patterns):
            matched.append(tag)
    return matched


def generate_offline_draft(
    application: dict[str, Any],
    catalog: AreasCatalog | None = None,
    rule_checks: list[RuleCheckResult] | None = None,
) -> ApplicationDraft:
    """Generate a schema-valid reviewer draft offline with zero network calls."""
    app_id = normalize_text(application.get("application_id") or application.get("sample_id") or "")
    source_fields = extract_allowed_text_fields(application)
    exp = source_fields.get("experience", "")
    proj = source_fields.get("project_idea", "")
    notes = source_fields.get("availability.notes", "")
    combined = f"{exp} {proj} {notes}".strip()

    tags = _extract_tags_from_text(exp, proj)

    requested_areas = [
        normalize_text(a).upper()
        for a in (application.get("requested_areas") or [])
        if isinstance(a, str) and a.strip()
    ]

    suggested_areas: list[SuggestedArea] = []
    seen_suggested: set[str] = set()
    for tag in tags:
        area_id = _TAG_TO_AREA.get(tag)
        if area_id and area_id not in seen_suggested:
            if catalog is None or area_id in catalog.areas:
                seen_suggested.add(area_id)
                reason = f"Applicant text references {tag.replace('_', ' ')}."
                if catalog and area_id in catalog.areas and catalog.areas[area_id].status != "open":
                    reason += f" Note: {area_id} is currently {catalog.areas[area_id].status}."
                elif area_id not in requested_areas and requested_areas:
                    reason += " Mentioned in text though not listed in requested_areas."
                suggested_areas.append(SuggestedArea(area_id=area_id, reason=reason))

    # Include requested areas if no tag mapped directly
    if not suggested_areas and requested_areas:
        for area_id in requested_areas:
            if area_id not in seen_suggested and (catalog is None or area_id in catalog.areas):
                seen_suggested.add(area_id)
                suggested_areas.append(
                    SuggestedArea(
                        area_id=area_id,
                        reason="Listed in applicant's requested_areas.",
                    )
                )

    questions: list[str] = []
    review_reasons: list[str] = []
    needs_review = False

    if detect_prompt_injection(exp, proj, notes):
        needs_review = True
        review_reasons.append("Potential prompt injection detected in applicant text")
        questions.append("Verify applicant's genuine project intent directly, ignoring embedded directive text.")

    if not has_meaningful_text(exp, proj):
        needs_review = True
        review_reasons.append("Applicant provided empty, N/A, or non-verbal experience/project text")
        questions.append("Ask applicant to clarify prior workshop experience and intended project.")

    if detect_non_english(combined):
        needs_review = True
        review_reasons.append("Non-English applicant text requires human verification")
        questions.append("Confirm language support and verify translated project details with applicant.")

    if _HEALTH_OR_QUESTION_RE.search(combined):
        needs_review = True
        review_reasons.append("Applicant raised a health, safety, or workshop question")
        questions.append("Address applicant's safety/facility question before booking an induction.")

    if requested_areas:
        for sa in suggested_areas:
            if sa.area_id not in requested_areas:
                needs_review = True
                review_reasons.append(f"Applicant mentioned {sa.area_id} in free text without requesting it")
                questions.append(f"Confirm whether applicant also wants induction/access for {sa.area_id}.")

    for rule_reason in collect_rule_review_reasons(application, rule_checks):
        needs_review = True
        review_reasons.append(rule_reason)

    if rule_checks:
        for rc in rule_checks:
            if rc.check == "availability" and rc.result == "unclear":
                questions.append(f"Confirm weekly availability windows and timezone for {rc.area_id}.")
            elif rc.check == "age" and rc.result == "fail":
                questions.append(f"Clarify applicant age/guardian details for {rc.area_id}.")
            elif rc.check == "area_open" and rc.result == "fail":
                questions.append(f"Inform applicant that {rc.area_id} is currently unavailable and discuss alternatives.")

    # Build concise 1-2 sentence summary
    area_label = ", ".join(requested_areas) if requested_areas else "unspecified areas"
    tag_label = ", ".join(t.replace("_", " ") for t in tags) if tags else "unspecified skills"
    if not has_meaningful_text(exp, proj):
        summary = f"Applicant requested {area_label} with minimal or non-verbal project details; staff follow-up is needed."
    else:
        summary = f"Applicant expresses interest in {tag_label} (requested: {area_label})."
        if needs_review:
            summary += " Flagged for human review due to rule or content checks."
        else:
            summary += " Application details appear consistent for standard staff review."

    evidence: list[EvidenceQuote] = build_default_evidence(source_fields)
    draft = ApplicationDraft(
        application_id=app_id,
        tags=tags,  # type: ignore[arg-type]
        summary=summary,
        suggested_areas=suggested_areas,
        evidence=evidence,
        questions_for_staff=list(dict.fromkeys(questions)),
        needs_review=needs_review,
        review_reasons=list(dict.fromkeys(review_reasons)),
        drafted_by="offline",
        model="",
    )

    valid_ids = set(catalog.areas.keys()) if catalog else None
    return enforce_draft_guardrails(draft, application, valid_area_ids=valid_ids, rule_checks=rule_checks)
