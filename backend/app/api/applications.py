"""REST endpoints for listing, filtering, and inspecting applications."""

from __future__ import annotations

import math
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.api import (
    ApplicationDetailResponse,
    ApplicationListItem,
    DecisionSummary,
    PaginatedApplicationsResponse,
    RuleCheckItem,
    RuleChecksExplorerResponse,
)
from app.schemas.draft import ApplicationDraft
from app.services.dataset_store import DatasetSnapshot, get_dataset_store
from app.services.decision_helpers import get_decision_history_for_app, get_latest_decisions_map
from app.utils.normalization import normalize_text

router = APIRouter(prefix="/api/applications", tags=["applications"])


def build_application_list_item(
    app_id: str,
    snapshot: DatasetSnapshot,
    latest_decisions: dict[str, DecisionSummary],
) -> ApplicationListItem:
    app = snapshot.applications[app_id]
    applicant = app.get("applicant") or {}
    checks = snapshot.rule_checks_by_app.get(app_id, [])
    counts = {"pass": 0, "fail": 0, "unclear": 0}
    for chk in checks:
        counts[chk.result] = counts.get(chk.result, 0) + 1

    if counts["fail"] > 0:
        overall = "fail"
    elif counts["unclear"] > 0:
        overall = "unclear"
    else:
        overall = "pass"

    draft = snapshot.drafts_by_app.get(app_id)
    return ApplicationListItem(
        application_id=app_id,
        applicant_name=normalize_text(applicant.get("name")),
        email=normalize_text(applicant.get("email")),
        phone=normalize_text(applicant.get("phone")),
        submitted_at=str(app.get("submitted_at") or ""),
        channel=str(app.get("channel") or ""),
        requested_areas=[str(a) for a in (app.get("requested_areas") or [])],
        overall_rule_status=overall,  # type: ignore[arg-type]
        rule_summary=counts,
        needs_review=draft.needs_review if draft else True,
        tags=list(draft.tags) if draft else [],
        latest_decision=latest_decisions.get(app_id),
    )


@router.get("", response_model=PaginatedApplicationsResponse)
def list_applications(
    search: str = Query(default="", description="Search by applicant name or application ID"),
    area: str = Query(default="", description="Filter by requested area ID"),
    rule_result: str = Query(default="", description="Filter by rule check result: pass, fail, or unclear"),
    needs_review: str = Query(default="", description="Filter by AI needs_review flag: true or false"),
    decision: str = Query(
        default="",
        description="Filter by staff decision: pending, book_induction, ask_more_info, decline",
    ),
    tag: str = Query(default="", description="Filter by AI tag"),
    sort: str = Query(default="date_desc", description="Sort order: date_desc or date_asc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> PaginatedApplicationsResponse:
    snapshot = get_dataset_store().ensure_loaded()
    latest_decisions = get_latest_decisions_map(db)

    items = [
        build_application_list_item(app_id, snapshot, latest_decisions)
        for app_id in snapshot.application_order
    ]

    q = search.strip().lower()
    if q:
        items = [
            it
            for it in items
            if q in it.application_id.lower()
            or q in it.applicant_name.lower()
            or q in it.email.lower()
        ]

    if area.strip():
        target_area = area.strip().upper()
        items = [it for it in items if target_area in it.requested_areas]

    if rule_result.strip():
        target_res = rule_result.strip().lower()
        if target_res == "pass":
            items = [it for it in items if it.overall_rule_status == "pass"]
        elif target_res in ("fail", "unclear"):
            items = [it for it in items if it.rule_summary.get(target_res, 0) > 0]

    if needs_review.strip().lower() in ("true", "false"):
        flag = needs_review.strip().lower() == "true"
        items = [it for it in items if it.needs_review is flag]

    if decision.strip():
        dec = decision.strip().lower()
        if dec == "pending":
            items = [it for it in items if it.latest_decision is None]
        else:
            items = [it for it in items if it.latest_decision and it.latest_decision.decision == dec]

    if tag.strip():
        target_tag = tag.strip().lower()
        items = [it for it in items if target_tag in it.tags]

    reverse = sort != "date_asc"
    items.sort(key=lambda it: it.submitted_at, reverse=reverse)

    total = len(items)
    total_pages = max(1, math.ceil(total / page_size))
    start = (page - 1) * page_size
    end = start + page_size

    return PaginatedApplicationsResponse(
        items=items[start:end],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/rules/explorer", response_model=RuleChecksExplorerResponse)
def explore_rule_checks(
    area: str = Query(default=""),
    check: str = Query(default=""),
    result: str = Query(default=""),
    search: str = Query(default=""),
) -> RuleChecksExplorerResponse:
    """Return filterable deterministic rule check rows with applicant name context."""
    snapshot = get_dataset_store().ensure_loaded()
    q = search.strip().lower()
    target_area = area.strip().upper()
    target_check = check.strip().lower()
    target_result = result.strip().lower()

    rows: list[dict[str, Any]] = []
    for rc in snapshot.all_rule_checks:
        if target_area and rc.area_id != target_area:
            continue
        if target_check and rc.check != target_check:
            continue
        if target_result and rc.result != target_result:
            continue
        app = snapshot.applications.get(rc.application_id, {})
        applicant_name = normalize_text((app.get("applicant") or {}).get("name"))
        if q and q not in rc.application_id.lower() and q not in applicant_name.lower() and q not in rc.detail.lower():
            continue
        rows.append(
            {
                "application_id": rc.application_id,
                "applicant_name": applicant_name,
                "area_id": rc.area_id,
                "check": rc.check,
                "result": rc.result,
                "detail": rc.detail,
            }
        )

    return RuleChecksExplorerResponse(items=rows, total=len(rows))


@router.get("/{application_id}", response_model=ApplicationDetailResponse)
def get_application_detail(application_id: str, db: Session = Depends(get_db)) -> ApplicationDetailResponse:
    snapshot = get_dataset_store().ensure_loaded()
    app = snapshot.applications.get(application_id)
    if app is None:
        raise HTTPException(status_code=404, detail=f"Application '{application_id}' not found")

    history = get_decision_history_for_app(db, application_id)
    return ApplicationDetailResponse(
        application=app,
        rule_checks=snapshot.rule_checks_by_app.get(application_id, []),
        draft=snapshot.drafts_by_app.get(application_id),
        latest_decision=history[0] if history else None,
        decision_history=history,
    )


@router.get("/{application_id}/rules", response_model=list[RuleCheckItem])
def get_application_rules(application_id: str) -> list[RuleCheckItem]:
    snapshot = get_dataset_store().ensure_loaded()
    if application_id not in snapshot.applications:
        raise HTTPException(status_code=404, detail=f"Application '{application_id}' not found")
    return snapshot.rule_checks_by_app.get(application_id, [])


@router.get("/{application_id}/draft", response_model=ApplicationDraft)
def get_application_draft(application_id: str) -> ApplicationDraft:
    snapshot = get_dataset_store().ensure_loaded()
    if application_id not in snapshot.applications:
        raise HTTPException(status_code=404, detail=f"Application '{application_id}' not found")
    draft = snapshot.drafts_by_app.get(application_id)
    if draft is None:
        raise HTTPException(status_code=404, detail=f"No draft found for '{application_id}'")
    return draft
