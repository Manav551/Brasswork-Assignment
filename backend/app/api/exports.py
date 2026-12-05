"""CSV export endpoints with spreadsheet formula-injection protection."""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.decision import DecisionRecord
from app.services.dataset_store import get_dataset_store
from app.utils.csv_safety import sanitize_csv_cell
from app.utils.normalization import normalize_text

router = APIRouter(prefix="/api/decisions", tags=["exports"])


@router.get("/export")
def export_decisions_csv(db: Session = Depends(get_db)) -> StreamingResponse:
    """Export all recorded human staff decisions as a formula-safe decisions.csv file."""
    snapshot = get_dataset_store().ensure_loaded()
    stmt = select(DecisionRecord).order_by(DecisionRecord.created_at.asc(), DecisionRecord.id.asc())
    rows = db.scalars(stmt).all()

    # Track whether each record is the latest decision for its application_id
    latest_id_by_app: dict[str, int] = {}
    for rec in rows:
        latest_id_by_app[rec.application_id] = rec.id

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "decision_id",
            "application_id",
            "applicant_name",
            "requested_areas",
            "decision",
            "reason",
            "staff_note",
            "is_current",
            "recorded_at",
        ]
    )

    for rec in rows:
        app_obj = snapshot.applications.get(rec.application_id, {})
        applicant_name = normalize_text((app_obj.get("applicant") or {}).get("name"))
        areas = ";".join(str(a) for a in (app_obj.get("requested_areas") or []))
        is_current = "true" if latest_id_by_app.get(rec.application_id) == rec.id else "false"
        writer.writerow(
            [
                sanitize_csv_cell(rec.id),
                sanitize_csv_cell(rec.application_id),
                sanitize_csv_cell(applicant_name),
                sanitize_csv_cell(areas),
                sanitize_csv_cell(rec.decision),
                sanitize_csv_cell(rec.reason),
                sanitize_csv_cell(rec.staff_note),
                sanitize_csv_cell(is_current),
                sanitize_csv_cell(rec.created_at.isoformat()),
            ]
        )

    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="decisions.csv"'},
    )
