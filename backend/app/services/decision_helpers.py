"""Shared database query helpers for staff decisions."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.decision import DecisionRecord
from app.schemas.api import DecisionSummary


def to_decision_summary(rec: DecisionRecord) -> DecisionSummary:
    return DecisionSummary(
        id=rec.id,
        application_id=rec.application_id,
        decision=rec.decision,  # type: ignore[arg-type]
        reason=rec.reason,
        staff_note=rec.staff_note,
        created_at=rec.created_at,
    )


def get_latest_decisions_map(db: Session) -> dict[str, DecisionSummary]:
    """Return the latest staff decision per application_id."""
    stmt = select(DecisionRecord).order_by(DecisionRecord.created_at.desc(), DecisionRecord.id.desc())
    rows = db.scalars(stmt).all()
    latest: dict[str, DecisionSummary] = {}
    for rec in rows:
        if rec.application_id not in latest:
            latest[rec.application_id] = to_decision_summary(rec)
    return latest


def get_decision_history_for_app(db: Session, application_id: str) -> list[DecisionSummary]:
    """Return full chronological decision history (newest first) for an application."""
    stmt = (
        select(DecisionRecord)
        .where(DecisionRecord.application_id == application_id)
        .order_by(DecisionRecord.created_at.desc(), DecisionRecord.id.desc())
    )
    return [to_decision_summary(rec) for rec in db.scalars(stmt).all()]
