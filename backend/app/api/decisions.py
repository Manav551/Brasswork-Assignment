"""REST endpoints for recording and viewing human staff decisions."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.decision import DecisionRecord
from app.schemas.api import DecisionCreateRequest, DecisionSummary
from app.services.dataset_store import get_dataset_store
from app.services.decision_helpers import get_decision_history_for_app, to_decision_summary
from app.utils.normalization import normalize_text

router = APIRouter(prefix="/api/decisions", tags=["decisions"])


@router.get("")
def list_decisions(db: Session = Depends(get_db)) -> dict[str, Any]:
    """List all recorded staff decisions in reverse chronological order."""
    snapshot = get_dataset_store().ensure_loaded()
    stmt = select(DecisionRecord).order_by(DecisionRecord.created_at.desc(), DecisionRecord.id.desc())
    rows = db.scalars(stmt).all()

    items: list[dict[str, Any]] = []
    for rec in rows:
        app_obj = snapshot.applications.get(rec.application_id, {})
        applicant_name = normalize_text((app_obj.get("applicant") or {}).get("name")) or rec.application_id
        items.append(
            {
                "id": rec.id,
                "application_id": rec.application_id,
                "applicant_name": applicant_name,
                "requested_areas": app_obj.get("requested_areas") or [],
                "decision": rec.decision,
                "reason": rec.reason,
                "staff_note": rec.staff_note,
                "created_at": rec.created_at.isoformat(),
            }
        )
    return {"items": items, "total": len(items)}


@router.post("", response_model=DecisionSummary, status_code=status.HTTP_201_CREATED)
def create_decision(
    payload: DecisionCreateRequest,
    db: Session = Depends(get_db),
) -> DecisionSummary:
    """Append a new human staff decision record without overwriting prior history."""
    snapshot = get_dataset_store().ensure_loaded()
    if payload.application_id not in snapshot.applications:
        raise HTTPException(
            status_code=404,
            detail=f"Application '{payload.application_id}' not found",
        )

    record = DecisionRecord(
        application_id=payload.application_id,
        decision=payload.decision,
        reason=payload.reason,
        staff_note=payload.staff_note,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return to_decision_summary(record)


@router.get("/{application_id}/history", response_model=list[DecisionSummary])
def get_decision_history(application_id: str, db: Session = Depends(get_db)) -> list[DecisionSummary]:
    """Return full chronological decision history for one application."""
    snapshot = get_dataset_store().ensure_loaded()
    if application_id not in snapshot.applications:
        raise HTTPException(status_code=404, detail=f"Application '{application_id}' not found")
    return get_decision_history_for_app(db, application_id)
