"""Analytics endpoints derived dynamically from processed outputs and decisions DB."""

from __future__ import annotations

from collections import Counter
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.applications import build_application_list_item
from app.database.session import get_db
from app.models.decision import DecisionRecord
from app.schemas.api import AreaCount, OverviewAnalyticsResponse
from app.services.dataset_store import get_dataset_store
from app.services.decision_helpers import get_latest_decisions_map
from app.utils.normalization import normalize_text

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview", response_model=OverviewAnalyticsResponse)
def get_analytics_overview(db: Session = Depends(get_db)) -> OverviewAnalyticsResponse:
    snapshot = get_dataset_store().ensure_loaded()
    latest_decisions = get_latest_decisions_map(db)

    current_count = len(snapshot.application_order)
    needs_review_count = sum(
        1 for app_id in snapshot.application_order
        if snapshot.drafts_by_app.get(app_id) and snapshot.drafts_by_app[app_id].needs_review
    )
    decisions_recorded_count = len(latest_decisions)
    awaiting_decision_count = max(0, current_count - decisions_recorded_count)

    # Channel distribution
    channel_counts = Counter(
        str(snapshot.applications[app_id].get("channel") or "unknown")
        for app_id in snapshot.application_order
    )
    applications_by_channel = [
        {"channel": ch, "count": count} for ch, count in sorted(channel_counts.items())
    ]

    # Rule result distribution
    rule_dist = Counter(rc.result for rc in snapshot.all_rule_checks)
    rule_result_distribution = [
        {"result": res, "count": rule_dist.get(res, 0)} for res in ("pass", "fail", "unclear")
    ]

    # Tag distribution
    tag_counts: Counter[str] = Counter()
    for draft in snapshot.drafts_by_app.values():
        for t in draft.tags:
            tag_counts[t] += 1
    tag_distribution = [
        {"tag": tag, "count": count} for tag, count in tag_counts.most_common()
    ]

    # Decision distribution
    dec_counts = Counter(d.decision for d in latest_decisions.values())
    decision_distribution = [
        {"decision": key, "count": dec_counts.get(key, 0)}
        for key in ("book_induction", "ask_more_info", "decline")
    ]

    # Area counts
    area_apps: Counter[str] = Counter()
    for app_id in snapshot.application_order:
        for area_id in snapshot.applications[app_id].get("requested_areas") or []:
            area_apps[str(area_id)] += 1

    area_rule_counts: dict[str, Counter[str]] = {}
    for rc in snapshot.all_rule_checks:
        area_rule_counts.setdefault(rc.area_id, Counter())[rc.result] += 1

    areas_out: list[AreaCount] = []
    seen_area_ids: set[str] = set()
    for area_id, cfg in snapshot.areas_catalog.areas.items():
        seen_area_ids.add(area_id)
        rc_counter = area_rule_counts.get(area_id, Counter())
        areas_out.append(
            AreaCount(
                area_id=area_id,
                name=cfg.name,
                status=cfg.status,
                capacity=cfg.capacity,
                application_count=area_apps.get(area_id, 0),
                pass_count=rc_counter.get("pass", 0),
                fail_count=rc_counter.get("fail", 0),
                unclear_count=rc_counter.get("unclear", 0),
            )
        )
    # Also include unknown requested areas (e.g. ROBOTICS)
    for area_id, count in area_apps.items():
        if area_id not in seen_area_ids:
            rc_counter = area_rule_counts.get(area_id, Counter())
            areas_out.append(
                AreaCount(
                    area_id=area_id,
                    name=f"{area_id} (Unknown)",
                    status="unknown",
                    capacity=0,
                    application_count=count,
                    pass_count=rc_counter.get("pass", 0),
                    fail_count=rc_counter.get("fail", 0),
                    unclear_count=rc_counter.get("unclear", 0),
                )
            )

    # Recent applications (sorted newest submitted_at)
    list_items = [
        build_application_list_item(app_id, snapshot, latest_decisions)
        for app_id in snapshot.application_order
    ]
    recent_applications = sorted(list_items, key=lambda it: it.submitted_at, reverse=True)[:6]

    # Recent staff decisions
    stmt = select(DecisionRecord).order_by(DecisionRecord.created_at.desc(), DecisionRecord.id.desc()).limit(8)
    recent_decisions_rows = db.scalars(stmt).all()
    recent_decisions: list[dict[str, Any]] = []
    for rec in recent_decisions_rows:
        app_obj = snapshot.applications.get(rec.application_id, {})
        applicant_name = normalize_text((app_obj.get("applicant") or {}).get("name")) or rec.application_id
        recent_decisions.append(
            {
                "id": rec.id,
                "application_id": rec.application_id,
                "applicant_name": applicant_name,
                "decision": rec.decision,
                "reason": rec.reason,
                "staff_note": rec.staff_note,
                "created_at": rec.created_at.isoformat(),
            }
        )

    return OverviewAnalyticsResponse(
        total_lines=snapshot.total_lines,
        valid_applications=snapshot.valid_lines,
        current_applications=current_count,
        rejected_count=len(snapshot.rejected_records),
        superseded_count=len(snapshot.superseded_records),
        needs_review_count=needs_review_count,
        decisions_recorded_count=decisions_recorded_count,
        awaiting_decision_count=awaiting_decision_count,
        applications_by_area=areas_out,
        applications_by_channel=applications_by_channel,
        rule_result_distribution=rule_result_distribution,
        tag_distribution=tag_distribution,
        decision_distribution=decision_distribution,
        recent_applications=recent_applications,
        recent_decisions=recent_decisions,
        rejected_records=snapshot.rejected_records,
        superseded_records=snapshot.superseded_records,
    )


@router.get("/areas", response_model=list[AreaCount])
def get_area_analytics(db: Session = Depends(get_db)) -> list[AreaCount]:
    return get_analytics_overview(db=db).applications_by_area
