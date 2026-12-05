"""Deterministic workshop rules engine for Brasswork Makerspace.

Evaluates area_open, age (including guardian requirement), induction validity,
and timezone-aware availability overlap strictly in Python without any LLM calls.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.utils.normalization import normalize_text

DEFAULT_REFERENCE_DATE = date(2026, 12, 1)

_WEEKDAY_MAP = {
    "mon": 0,
    "monday": 0,
    "tue": 1,
    "tuesday": 1,
    "wed": 2,
    "wednesday": 2,
    "thu": 3,
    "thursday": 3,
    "fri": 4,
    "friday": 4,
    "sat": 5,
    "saturday": 5,
    "sun": 6,
    "sunday": 6,
}

_TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")


@dataclass(frozen=True, slots=True)
class AreaConfig:
    """Workshop area configuration loaded from areas.json."""

    area_id: str
    name: str
    min_age: int
    guardian_below: int
    induction: str
    open_slots: list[tuple[str, str, str]]
    capacity: int
    status: str
    closed_until: str | None = None
    note: str | None = None


@dataclass(frozen=True, slots=True)
class AreasCatalog:
    """Complete areas.json specification."""

    as_of: date
    slot_timezone: str
    areas: dict[str, AreaConfig]


@dataclass(frozen=True, slots=True)
class RuleCheckResult:
    """Single row for rule_checks.csv."""

    application_id: str
    area_id: str
    check: str
    result: str  # "pass" | "fail" | "unclear"
    detail: str


def load_areas_catalog(areas_path: Path) -> AreasCatalog:
    """Load and parse areas.json."""
    raw = json.loads(areas_path.read_text(encoding="utf-8"))
    as_of_str = raw.get("as_of")
    as_of = date.fromisoformat(as_of_str) if as_of_str else DEFAULT_REFERENCE_DATE
    slot_tz = raw.get("slot_timezone") or "Asia/Kolkata"

    areas: dict[str, AreaConfig] = {}
    for entry in raw.get("areas", []):
        area_id = entry["area_id"]
        slots = [tuple(slot) for slot in entry.get("open_slots", [])]
        areas[area_id] = AreaConfig(
            area_id=area_id,
            name=entry.get("name", area_id),
            min_age=int(entry["min_age"]),
            guardian_below=int(entry["guardian_below"]),
            induction=str(entry["induction"]),
            open_slots=slots,  # type: ignore[arg-type]
            capacity=int(entry.get("capacity", 0)),
            status=str(entry.get("status", "closed")).lower(),
            closed_until=entry.get("closed_until"),
            note=entry.get("note"),
        )
    return AreasCatalog(as_of=as_of, slot_timezone=slot_tz, areas=areas)


def _subtract_one_year(ref: date) -> date:
    """Return the date exactly 12 calendar months before ref."""
    try:
        return date(ref.year - 1, ref.month, ref.day)
    except ValueError:
        # Handle Feb 29 -> Feb 28 in non-leap year
        return date(ref.year - 1, ref.month, 28)


def _parse_iso_date(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def check_age_and_guardian(
    application: dict[str, Any],
    area: AreaConfig,
    reference_date: date,
) -> RuleCheckResult:
    """Evaluate age minimum and guardian requirement against reference_date."""
    app_id = normalize_text(application["application_id"])
    applicant = application.get("applicant") or {}
    dob = _parse_iso_date(applicant.get("date_of_birth"))

    if dob is None or dob > reference_date:
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="age",
            result="unclear",
            detail="Missing or invalid date_of_birth; cannot verify age on 2026-12-01",
        )

    age = reference_date.year - dob.year - ((reference_date.month, reference_date.day) < (dob.month, dob.day))
    stated_age = applicant.get("stated_age")
    mismatch_note = ""
    if isinstance(stated_age, int) and stated_age != age:
        mismatch_note = f" (note: stated_age={stated_age} differs from DOB age {age})"

    if age < area.min_age:
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="age",
            result="fail",
            detail=f"Applicant age {age} on {reference_date.isoformat()} is below min_age {area.min_age}{mismatch_note}",
        )

    if age < area.guardian_below:
        guardian = application.get("guardian")
        guardian_name = normalize_text(guardian.get("name")) if isinstance(guardian, dict) else ""
        if not guardian_name:
            return RuleCheckResult(
                application_id=app_id,
                area_id=area.area_id,
                check="age",
                result="fail",
                detail=(
                    f"Applicant age {age} is below guardian_below {area.guardian_below} "
                    f"and no named guardian is on record{mismatch_note}"
                ),
            )
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="age",
            result="pass",
            detail=(
                f"Applicant age {age} meets min_age {area.min_age}; "
                f"named guardian '{guardian_name}' provided (guardian_below {area.guardian_below}){mismatch_note}"
            ),
        )

    return RuleCheckResult(
        application_id=app_id,
        area_id=area.area_id,
        check="age",
        result="pass",
        detail=f"Applicant age {age} on {reference_date.isoformat()} meets min_age {area.min_age}{mismatch_note}",
    )


def check_induction(
    application: dict[str, Any],
    area: AreaConfig,
    reference_date: date,
) -> RuleCheckResult:
    """Verify whether the applicant already holds a valid (<= 12 months) induction."""
    app_id = normalize_text(application["application_id"])
    required = area.induction
    raw_inductions = application.get("inductions")

    if raw_inductions is None:
        raw_inductions = []
    if not isinstance(raw_inductions, list):
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="induction",
            result="unclear",
            detail="Invalid inductions format",
        )

    cutoff = _subtract_one_year(reference_date)
    expired_dates: list[date] = []
    invalid_entries = False

    for entry in raw_inductions:
        if not isinstance(entry, dict):
            invalid_entries = True
            continue
        if normalize_text(entry.get("induction")) != required:
            continue

        completed = _parse_iso_date(entry.get("completed_on"))
        if completed is None or completed > reference_date:
            invalid_entries = True
            continue

        if completed >= cutoff:
            return RuleCheckResult(
                application_id=app_id,
                area_id=area.area_id,
                check="induction",
                result="pass",
                detail=(
                    f"Valid induction {required} completed on {completed.isoformat()} "
                    f"(within 12 months of {reference_date.isoformat()})"
                ),
            )
        expired_dates.append(completed)

    if invalid_entries:
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="induction",
            result="unclear",
            detail=f"Induction record for {required} has missing, future, or unparseable completion date",
        )

    if expired_dates:
        latest_expired = max(expired_dates)
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="induction",
            result="fail",
            detail=(
                f"Expired induction {required} (completed {latest_expired.isoformat()}; "
                f"must be on or after {cutoff.isoformat()})"
            ),
        )

    return RuleCheckResult(
        application_id=app_id,
        area_id=area.area_id,
        check="induction",
        result="fail",
        detail=f"No valid {required} induction on record; induction required before access",
    )


def _parse_hhmm(raw: Any, allow_2400: bool = False) -> tuple[time, int] | None:
    """Parse HH:MM into (time_obj, day_offset). Returns day_offset=1 for '24:00'."""
    if not isinstance(raw, str):
        return None
    match = _TIME_RE.match(raw.strip())
    if not match:
        return None
    hour, minute = int(match.group(1)), int(match.group(2))
    if allow_2400 and hour == 24 and minute == 0:
        return time(0, 0), 1
    if 0 <= hour <= 23 and 0 <= minute <= 59:
        return time(hour, minute), 0
    return None


def _window_to_utc_interval(
    day_str: Any,
    from_str: Any,
    to_str: Any,
    tz: ZoneInfo,
    week_monday: date,
) -> tuple[datetime, datetime] | None:
    """Convert a weekly (day, from, to) window in tz to an exact UTC datetime interval."""
    if not isinstance(day_str, str):
        return None
    weekday = _WEEKDAY_MAP.get(day_str.strip().lower())
    if weekday is None:
        return None

    parsed_from = _parse_hhmm(from_str, allow_2400=False)
    parsed_to = _parse_hhmm(to_str, allow_2400=True)
    if parsed_from is None or parsed_to is None:
        return None

    start_time, _ = parsed_from
    end_time, end_offset = parsed_to

    slot_date = week_monday + timedelta(days=weekday)
    start_local = datetime.combine(slot_date, start_time, tzinfo=tz)

    if end_offset == 1:
        end_date = slot_date + timedelta(days=1)
    elif end_time < start_time or (end_time == time(0, 0) and start_time > time(0, 0)):
        # Overnight window (e.g. Wed 21:00 to 00:00 or 22:00 to 02:00)
        end_date = slot_date + timedelta(days=1)
    elif end_time == start_time:
        # Zero-length window such as 00:00 to 00:00 or 10:00 to 10:00 is invalid
        return None
    else:
        end_date = slot_date

    end_local = datetime.combine(end_date, end_time, tzinfo=tz)
    return start_local.astimezone(ZoneInfo("UTC")), end_local.astimezone(ZoneInfo("UTC"))


def check_availability(
    application: dict[str, Any],
    area: AreaConfig,
    slot_timezone: str,
    reference_date: date,
) -> RuleCheckResult:
    """Check whether any availability window overlaps an area open slot by >= 60 minutes."""
    app_id = normalize_text(application["application_id"])
    availability = application.get("availability")
    if not isinstance(availability, dict):
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="availability",
            result="unclear",
            detail="Missing availability object",
        )

    tz_name = normalize_text(availability.get("timezone"))
    if not tz_name:
        notes = normalize_text(availability.get("notes"))
        extra = f"; notes='{notes}'" if notes else ""
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="availability",
            result="unclear",
            detail=f"Missing availability timezone{extra}",
        )

    try:
        applicant_tz = ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError):
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="availability",
            result="unclear",
            detail=f"Invalid IANA timezone '{tz_name}'",
        )

    area_tz = ZoneInfo(slot_timezone)
    windows = availability.get("windows")
    if not isinstance(windows, list) or len(windows) == 0:
        notes = normalize_text(availability.get("notes"))
        if notes:
            return RuleCheckResult(
                application_id=app_id,
                area_id=area.area_id,
                check="availability",
                result="unclear",
                detail=f"No structured availability windows; free-text notes: '{notes}'",
            )
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="availability",
            result="fail",
            detail="No availability windows provided",
        )

    # Anchor week to the Monday of reference_date's week (2026-11-30 for 2026-12-01)
    anchor_monday = reference_date - timedelta(days=reference_date.weekday())

    applicant_intervals: list[tuple[datetime, datetime]] = []
    invalid_windows = 0
    for win in windows:
        if not isinstance(win, dict):
            invalid_windows += 1
            continue
        interval = _window_to_utc_interval(
            win.get("day"), win.get("from"), win.get("to"), applicant_tz, anchor_monday
        )
        if interval is None:
            invalid_windows += 1
        else:
            applicant_intervals.append(interval)

    if not applicant_intervals:
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="availability",
            result="unclear",
            detail=f"Availability windows in timezone '{tz_name}' have invalid day/time ranges",
        )

    # Expand area open_slots across [-1, 0, +1] weeks to handle timezone boundary wraparound
    slot_intervals: list[tuple[datetime, datetime]] = []
    for week_offset in (-1, 0, 1):
        monday = anchor_monday + timedelta(days=7 * week_offset)
        for day_str, start_str, end_str in area.open_slots:
            interval = _window_to_utc_interval(day_str, start_str, end_str, area_tz, monday)
            if interval is not None:
                slot_intervals.append(interval)

    max_overlap_minutes = 0.0
    for a_start, a_end in applicant_intervals:
        for s_start, s_end in slot_intervals:
            overlap_sec = (min(a_end, s_end) - max(a_start, s_start)).total_seconds()
            if overlap_sec > 0:
                max_overlap_minutes = max(max_overlap_minutes, overlap_sec / 60.0)

    if max_overlap_minutes >= 60.0:
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="availability",
            result="pass",
            detail=(
                f"Overlap of {int(round(max_overlap_minutes))} min with {area.area_id} open slots "
                f"(requires >= 60 min; {tz_name} converted to {slot_timezone})"
            ),
        )

    if invalid_windows > 0:
        return RuleCheckResult(
            application_id=app_id,
            area_id=area.area_id,
            check="availability",
            result="unclear",
            detail=(
                f"Max valid overlap {int(round(max_overlap_minutes))} min (< 60 min), "
                f"and {invalid_windows} window(s) could not be parsed"
            ),
        )

    return RuleCheckResult(
        application_id=app_id,
        area_id=area.area_id,
        check="availability",
        result="fail",
        detail=(
            f"Max overlap is {int(round(max_overlap_minutes))} min with {area.area_id} open slots "
            f"(requires >= 60 min; {tz_name} converted to {slot_timezone})"
        ),
    )


def evaluate_application_rules(
    application: dict[str, Any],
    catalog: AreasCatalog,
    reference_date: date = DEFAULT_REFERENCE_DATE,
) -> list[RuleCheckResult]:
    """Evaluate all deterministic rules for every requested area of an application."""
    app_id = normalize_text(application["application_id"])
    results: list[RuleCheckResult] = []
    seen_areas: set[str] = set()

    for raw_area_id in application.get("requested_areas", []):
        area_id = normalize_text(raw_area_id)
        if not area_id or area_id in seen_areas:
            continue
        seen_areas.add(area_id)

        area = catalog.areas.get(area_id)
        if area is None:
            results.append(
                RuleCheckResult(
                    application_id=app_id,
                    area_id=area_id,
                    check="area_open",
                    result="fail",
                    detail=f"Unknown workshop area '{area_id}'",
                )
            )
            continue

        if area.status != "open":
            extra = f" ({area.note})" if area.note else ""
            results.append(
                RuleCheckResult(
                    application_id=app_id,
                    area_id=area_id,
                    check="area_open",
                    result="fail",
                    detail=f"Area '{area.name}' is {area.status}{extra}",
                )
            )
            continue

        results.append(
            RuleCheckResult(
                application_id=app_id,
                area_id=area_id,
                check="area_open",
                result="pass",
                detail=f"Area '{area.name}' is open",
            )
        )
        results.append(check_age_and_guardian(application, area, reference_date))
        results.append(check_induction(application, area, reference_date))
        results.append(check_availability(application, area, catalog.slot_timezone, reference_date))

    return results
