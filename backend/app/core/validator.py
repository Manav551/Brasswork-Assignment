"""Line-by-line JSONL ingestion and independent application validation."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.utils.normalization import normalize_email, normalize_phone, normalize_text

_APP_ID_REGEX = re.compile(r'"application_id"\s*:\s*"([^"]+)"')


@dataclass(slots=True)
class ValidApplicationRecord:
    """A validated application record with its original 1-based line number."""

    line_number: int
    data: dict[str, Any]
    submitted_at_dt: datetime


@dataclass(slots=True)
class RejectedApplicationRecord:
    """A rejected JSONL line with original line number and rejection reason."""

    line_number: int
    application_id: str
    reason: str


def parse_submitted_at(value: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp with offset into an aware UTC datetime."""
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _extract_raw_app_id(raw_line: str) -> str:
    match = _APP_ID_REGEX.search(raw_line)
    return match.group(1).strip() if match else ""


def validate_application_dict(obj: Any, line_number: int) -> tuple[ValidApplicationRecord | None, RejectedApplicationRecord | None]:
    """Validate a parsed JSON object against required application fields and types."""
    if not isinstance(obj, dict):
        return None, RejectedApplicationRecord(
            line_number=line_number,
            application_id="",
            reason=f"Expected JSON object, got {type(obj).__name__}",
        )

    raw_app_id = obj.get("application_id")
    app_id = normalize_text(raw_app_id)
    if not isinstance(raw_app_id, str) or not app_id:
        return None, RejectedApplicationRecord(
            line_number=line_number,
            application_id="",
            reason="Missing or invalid application_id",
        )

    reasons: list[str] = []

    applicant = obj.get("applicant")
    if not isinstance(applicant, dict):
        reasons.append("Missing or invalid applicant object")
    else:
        name = normalize_text(applicant.get("name"))
        if not name:
            reasons.append("Missing applicant name")

        email = normalize_email(applicant.get("email"))
        phone_raw = normalize_text(applicant.get("phone"))
        phone_digits = normalize_phone(phone_raw)
        if not email and not phone_digits and not phone_raw:
            reasons.append("Missing contact method (email or phone required)")

    requested_areas = obj.get("requested_areas")
    if not isinstance(requested_areas, list) or len(requested_areas) == 0:
        reasons.append("Missing requested_areas (at least one area required)")
    elif not all(isinstance(area, str) and area.strip() for area in requested_areas):
        reasons.append("Invalid requested_areas entry (expected non-empty strings)")

    if obj.get("guardian") is not None and not isinstance(obj.get("guardian"), dict):
        reasons.append("Invalid guardian field (expected object or null)")

    if obj.get("availability") is not None and not isinstance(obj.get("availability"), dict):
        reasons.append("Invalid availability field (expected object or null)")

    if obj.get("inductions") is not None and not isinstance(obj.get("inductions"), list):
        reasons.append("Invalid inductions field (expected list or null)")

    submitted_raw = obj.get("submitted_at")
    submitted_dt = parse_submitted_at(submitted_raw)
    if submitted_raw is not None and submitted_dt is None:
        reasons.append("Invalid submitted_at timestamp")

    if reasons:
        return None, RejectedApplicationRecord(
            line_number=line_number,
            application_id=app_id,
            reason="; ".join(reasons),
        )

    effective_dt = submitted_dt if submitted_dt is not None else datetime.min.replace(tzinfo=timezone.utc)
    return ValidApplicationRecord(
        line_number=line_number,
        data=obj,
        submitted_at_dt=effective_dt,
    ), None


def ingest_applications_jsonl(jsonl_path: Path) -> tuple[list[ValidApplicationRecord], list[RejectedApplicationRecord]]:
    """Read an applications.jsonl file line by line and validate each record independently."""
    valid_records: list[ValidApplicationRecord] = []
    rejected_records: list[RejectedApplicationRecord] = []

    with jsonl_path.open("r", encoding="utf-8") as handle:
        for line_number, raw_line in enumerate(handle, start=1):
            stripped = raw_line.strip()
            if not stripped:
                rejected_records.append(
                    RejectedApplicationRecord(
                        line_number=line_number,
                        application_id="",
                        reason="Empty line; expected JSON object",
                    )
                )
                continue

            try:
                parsed = json.loads(stripped)
            except json.JSONDecodeError as exc:
                rejected_records.append(
                    RejectedApplicationRecord(
                        line_number=line_number,
                        application_id=_extract_raw_app_id(stripped),
                        reason=f"Malformed JSON: {exc.msg}",
                    )
                )
                continue

            valid_rec, rejected_rec = validate_application_dict(parsed, line_number)
            if valid_rec is not None:
                valid_records.append(valid_rec)
            elif rejected_rec is not None:
                rejected_records.append(rejected_rec)

    return valid_records, rejected_records
