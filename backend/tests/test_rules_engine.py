"""Unit tests for the deterministic workshop rules engine."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from app.core.rules_engine import (
    DEFAULT_REFERENCE_DATE,
    evaluate_application_rules,
    load_areas_catalog,
)

DATA_AREAS_PATH = Path(__file__).resolve().parents[2] / "data" / "areas.json"


@pytest.fixture(scope="module")
def catalog():
    return load_areas_catalog(DATA_AREAS_PATH)


def _base_app(
    app_id: str = "APP-TEST",
    dob: str | None = "1995-05-10",
    stated_age: int | None = None,
    guardian: dict | None = None,
    areas: list[str] | None = None,
    inductions: list[dict] | None = None,
    tz: str | None = "Asia/Kolkata",
    windows: list[dict] | None = None,
    notes: str = "",
) -> dict:
    applicant: dict = {"name": "Test Maker", "email": "maker@example.org", "phone": "7000012345"}
    if dob is not None:
        applicant["date_of_birth"] = dob
    if stated_age is not None:
        applicant["stated_age"] = stated_age

    return {
        "application_id": app_id,
        "submitted_at": "2026-11-15T10:00:00+05:30",
        "channel": "web",
        "applicant": applicant,
        "guardian": guardian,
        "requested_areas": ["WOOD"] if areas is None else areas,
        "availability": {
            "timezone": tz,
            "windows": [{"day": "Sat", "from": "10:00", "to": "12:00"}] if windows is None else windows,
            "notes": notes,
        },
        "inductions": [] if inductions is None else inductions,
    }


def _by_check(rows) -> dict[tuple[str, str], object]:
    return {(r.area_id, r.check): r for r in rows}


def test_closed_and_unknown_areas_emit_only_area_open(catalog) -> None:
    app = _base_app(areas=["LASER", "ROBOTICS", "ELEC"], windows=[{"day": "Mon", "from": "17:00", "to": "19:00"}])
    rows = evaluate_application_rules(app, catalog, DEFAULT_REFERENCE_DATE)
    laser_rows = [r for r in rows if r.area_id == "LASER"]
    robotics_rows = [r for r in rows if r.area_id == "ROBOTICS"]
    elec_rows = [r for r in rows if r.area_id == "ELEC"]

    assert len(laser_rows) == 1
    assert laser_rows[0].check == "area_open"
    assert laser_rows[0].result == "fail"

    assert len(robotics_rows) == 1
    assert robotics_rows[0].check == "area_open"
    assert robotics_rows[0].result == "fail"

    assert [r.check for r in elec_rows] == ["area_open", "age", "induction", "availability"]
    assert elec_rows[0].result == "pass"


def test_age_and_guardian_rules(catalog) -> None:
    # WOOD: min_age=16, guardian_below=18
    # Exactly 16 on 2026-12-01 without guardian -> fail (needs guardian below 18)
    app_16_no_guard = _base_app(dob="2010-12-01", guardian=None, areas=["WOOD"])
    checks = _by_check(evaluate_application_rules(app_16_no_guard, catalog, DEFAULT_REFERENCE_DATE))
    assert checks[("WOOD", "age")].result == "fail"

    # 16 with unnamed guardian -> fail
    app_16_unnamed = _base_app(dob="2010-12-01", guardian={"name": "  "}, areas=["WOOD"])
    checks = _by_check(evaluate_application_rules(app_16_unnamed, catalog, DEFAULT_REFERENCE_DATE))
    assert checks[("WOOD", "age")].result == "fail"

    # 16 with named guardian -> pass
    app_16_guard = _base_app(dob="2010-12-01", guardian={"name": "Parent Name", "relationship": "parent"}, areas=["WOOD"])
    checks = _by_check(evaluate_application_rules(app_16_guard, catalog, DEFAULT_REFERENCE_DATE))
    assert checks[("WOOD", "age")].result == "pass"

    # 15 on 2026-12-01 (turns 16 tomorrow) even with guardian -> fail min_age
    app_15 = _base_app(dob="2010-12-02", guardian={"name": "Parent Name"}, areas=["WOOD"])
    checks = _by_check(evaluate_application_rules(app_15, catalog, DEFAULT_REFERENCE_DATE))
    assert checks[("WOOD", "age")].result == "fail"

    # Missing DOB -> unclear
    app_no_dob = _base_app(dob=None, areas=["WOOD"])
    checks = _by_check(evaluate_application_rules(app_no_dob, catalog, DEFAULT_REFERENCE_DATE))
    assert checks[("WOOD", "age")].result == "unclear"

    # Stated age 19 contradicts DOB 2011-04-07 (15) -> uses DOB (15 < 16 guardian_below for ELEC)
    app_mismatch = _base_app(dob="2011-04-07", stated_age=19, guardian=None, areas=["ELEC"], windows=[{"day": "Mon", "from": "17:00", "to": "19:00"}])
    checks = _by_check(evaluate_application_rules(app_mismatch, catalog, DEFAULT_REFERENCE_DATE))
    assert checks[("ELEC", "age")].result == "fail"
    assert "stated_age=19" in checks[("ELEC", "age")].detail


def test_induction_validity_rules(catalog) -> None:
    # Exactly 12 months before 2026-12-01 -> 2025-12-01 -> pass
    app_valid = _base_app(areas=["ELEC"], inductions=[{"induction": "IND-ELEC", "completed_on": "2025-12-01"}])
    assert _by_check(evaluate_application_rules(app_valid, catalog, DEFAULT_REFERENCE_DATE))[("ELEC", "induction")].result == "pass"

    # Older than 12 months -> 2025-11-28 -> fail
    app_expired = _base_app(areas=["ELEC"], inductions=[{"induction": "IND-ELEC", "completed_on": "2025-11-28"}])
    check = _by_check(evaluate_application_rules(app_expired, catalog, DEFAULT_REFERENCE_DATE))[("ELEC", "induction")]
    assert check.result == "fail"
    assert "Expired" in check.detail

    # Missing -> fail
    app_missing = _base_app(areas=["ELEC"], inductions=[])
    assert _by_check(evaluate_application_rules(app_missing, catalog, DEFAULT_REFERENCE_DATE))[("ELEC", "induction")].result == "fail"

    # Unparseable/invalid date -> unclear
    app_bad_date = _base_app(areas=["ELEC"], inductions=[{"induction": "IND-ELEC", "completed_on": "not-a-date"}])
    assert _by_check(evaluate_application_rules(app_bad_date, catalog, DEFAULT_REFERENCE_DATE))[("ELEC", "induction")].result == "unclear"


def test_availability_overlap_timezones_and_dst(catalog) -> None:
    # WOOD open Sat 10:00-16:00 Asia/Kolkata
    # Exactly 60 min overlap -> pass
    app_60 = _base_app(areas=["WOOD"], windows=[{"day": "Sat", "from": "09:00", "to": "11:00"}])
    assert _by_check(evaluate_application_rules(app_60, catalog, DEFAULT_REFERENCE_DATE))[("WOOD", "availability")].result == "pass"

    # 59 min overlap -> fail
    app_59 = _base_app(areas=["WOOD"], windows=[{"day": "Sat", "from": "09:00", "to": "10:59"}])
    assert _by_check(evaluate_application_rules(app_59, catalog, DEFAULT_REFERENCE_DATE))[("WOOD", "availability")].result == "fail"

    # Europe/London in Dec 2026 is UTC+0 (Asia/Kolkata is UTC+5:30).
    # ELEC Mon 17:00-20:00 IST == Mon 11:30-14:30 GMT.
    # Applicant Mon 10:30-13:00 London -> 16:00-18:30 IST -> 90 min overlap -> pass
    app_london = _base_app(areas=["ELEC"], tz="Europe/London", windows=[{"day": "Mon", "from": "10:30", "to": "13:00"}])
    assert _by_check(evaluate_application_rules(app_london, catalog, DEFAULT_REFERENCE_DATE))[("ELEC", "availability")].result == "pass"

    # Same London window 10:30-12:00 in Summer (July 2026, BST=UTC+1 -> IST is +4:30 ahead)
    # 10:30-12:00 BST == 15:00-16:30 IST -> 0 min overlap with 17:00-20:00 IST -> fail!
    app_london_summer = _base_app(areas=["ELEC"], tz="Europe/London", windows=[{"day": "Mon", "from": "10:30", "to": "12:00"}])
    assert _by_check(evaluate_application_rules(app_london_summer, catalog, date(2026, 7, 1)))[("ELEC", "availability")].result == "fail"
    # Whereas in Winter (Dec 2026, GMT=UTC+0 -> IST is +5:30 ahead): 10:30-12:00 GMT == 16:00-17:30 IST -> 30 min (<60 -> fail),
    # and 10:30-12:30 GMT == 16:00-18:00 IST -> 60 min (pass in winter, while 10:30-12:30 BST == 15:00-17:00 IST -> 0 min fail in summer!)
    app_dst_diff = _base_app(areas=["ELEC"], tz="Europe/London", windows=[{"day": "Mon", "from": "10:30", "to": "12:30"}])
    assert _by_check(evaluate_application_rules(app_dst_diff, catalog, date(2026, 12, 1)))[("ELEC", "availability")].result == "pass"
    assert _by_check(evaluate_application_rules(app_dst_diff, catalog, date(2026, 7, 1)))[("ELEC", "availability")].result == "fail"

    # Overnight / 00:00 end window: Asia/Singapore (+08:00) Wed 21:00-00:00 == Wed 18:30-21:30 IST
    # TEXT Wed 18:00-21:00 IST -> 150 min overlap -> pass
    app_overnight = _base_app(areas=["TEXT"], tz="Asia/Singapore", windows=[{"day": "Wed", "from": "21:00", "to": "00:00"}])
    assert _by_check(evaluate_application_rules(app_overnight, catalog, DEFAULT_REFERENCE_DATE))[("TEXT", "availability")].result == "pass"

    # Missing timezone -> unclear
    app_no_tz = _base_app(areas=["ELEC"], tz=None)
    assert _by_check(evaluate_application_rules(app_no_tz, catalog, DEFAULT_REFERENCE_DATE))[("ELEC", "availability")].result == "unclear"

    # Invalid timezone -> unclear
    app_bad_tz = _base_app(areas=["ELEC"], tz="Mars/Olympus")
    assert _by_check(evaluate_application_rules(app_bad_tz, catalog, DEFAULT_REFERENCE_DATE))[("ELEC", "availability")].result == "unclear"
