"""Unit tests for JSONL ingestion, validation, and duplicate handling."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

from app.core.pipeline import run_pipeline

REAL_AREAS_PATH = Path(__file__).resolve().parents[2] / "data" / "areas.json"


def _make_app(
    app_id: str = "APP-10001",
    name: str = "Ada Lovelace",
    email: str = "ada@example.com",
    phone: str = "+91 70000 11111",
    areas: list[str] | None = None,
    submitted_at: str = "2026-11-10T10:00:00+05:30",
    dob: str = "1995-01-15",
) -> dict:
    return {
        "application_id": app_id,
        "submitted_at": submitted_at,
        "channel": "web",
        "applicant": {
            "name": name,
            "email": email,
            "phone": phone,
            "date_of_birth": dob,
        },
        "guardian": None,
        "requested_areas": ["ELEC"] if areas is None else areas,
        "availability": {
            "timezone": "Asia/Kolkata",
            "windows": [{"day": "Mon", "from": "17:00", "to": "19:00"}],
            "notes": "",
        },
        "experience": "Soldering kits.",
        "project_idea": "LED clock.",
        "inductions": [],
    }


def _write_jsonl(path: Path, lines: list[str | dict]) -> None:
    shutil.copyfile(REAL_AREAS_PATH, path.parent / "areas.json")
    with path.open("w", encoding="utf-8") as handle:
        for item in lines:
            if isinstance(item, dict):
                handle.write(json.dumps(item) + "\n")
            else:
                handle.write(item + "\n")


def test_ingestion_valid_and_rejected_lines(tmp_path: Path) -> None:
    input_dir = tmp_path / "data"
    output_dir = tmp_path / "output"
    input_dir.mkdir()

    _write_jsonl(
        input_dir / "applications.jsonl",
        [
            _make_app(app_id="APP-1"),
            '{"application_id": "APP-BAD-JSON", "broken": ',
            _make_app(app_id="", name="No ID"),
            _make_app(app_id="APP-NO-NAME", name="   "),
            _make_app(app_id="APP-NO-CONTACT", email="", phone=""),
            _make_app(app_id="APP-NO-AREA", areas=[]),
            _make_app(app_id="APP-PHONE-ONLY", name="Grace Hopper", email="", phone="07000123456"),
        ],
    )

    summary = run_pipeline(input_dir=input_dir, output_dir=output_dir, offline=True)
    assert summary.total_lines == 7
    assert summary.rejected_count == 5
    assert summary.current_applications == 2

    with (output_dir / "rejected.csv").open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 5
    assert [int(r["line_number"]) for r in rows] == [2, 3, 4, 5, 6]
    assert rows[0]["application_id"] == "APP-BAD-JSON"
    assert "Malformed JSON" in rows[0]["reason"]
    assert rows[2]["application_id"] == "APP-NO-NAME"
    assert rows[3]["application_id"] == "APP-NO-CONTACT"
    assert rows[4]["application_id"] == "APP-NO-AREA"


def test_duplicate_handling_latest_wins_and_zero_width_email(tmp_path: Path) -> None:
    input_dir = tmp_path / "data"
    output_dir = tmp_path / "output"
    input_dir.mkdir()

    _write_jsonl(
        input_dir / "applications.jsonl",
        [
            _make_app(
                app_id="APP-OLD",
                name="Zoya Menon",
                email="zoya.menon66@example.com",
                phone="70007-16149",
                submitted_at="2026-11-05T10:00:00+05:30",
            ),
            _make_app(
                app_id="APP-NEW",
                name="Zoya Menon",
                email="ZOYA.MENON66\u200b@EXAMPLE.COM",
                phone="07000546352",
                submitted_at="2026-11-20T18:00:00+05:30",
            ),
            # Exact duplicate application_id should collapse without self-superseding
            _make_app(app_id="APP-EXACT", name="Akash Pillai", email="akash@example.org", phone="70000-59432"),
            _make_app(app_id="APP-EXACT", name="Akash Pillai", email="akash@example.org", phone="70000-59432"),
        ],
    )

    summary = run_pipeline(input_dir=input_dir, output_dir=output_dir, offline=True)
    assert summary.superseded_count == 1
    assert summary.current_applications == 2

    with (output_dir / "superseded.csv").open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows == [{"application_id": "APP-OLD", "replaced_by": "APP-NEW"}]


def test_siblings_sharing_family_email_are_not_merged(tmp_path: Path) -> None:
    input_dir = tmp_path / "data"
    output_dir = tmp_path / "output"
    input_dir.mkdir()

    _write_jsonl(
        input_dir / "applications.jsonl",
        [
            _make_app(
                app_id="APP-SIB1",
                name="Kiran Kulkarni",
                email="kulkarni.family@example.net",
                phone="+91 70002 88465",
                dob="2011-03-23",
                submitted_at="2026-11-13T14:31:00+05:30",
            ),
            _make_app(
                app_id="APP-SIB2",
                name="Divya Kulkarni",
                email="kulkarni.family@example.net",
                phone="70004-98730",
                dob="2013-09-29",
                submitted_at="2026-11-21T01:12:00+05:30",
            ),
        ],
    )

    summary = run_pipeline(input_dir=input_dir, output_dir=output_dir, offline=True)
    assert summary.superseded_count == 0
    assert summary.current_applications == 2
