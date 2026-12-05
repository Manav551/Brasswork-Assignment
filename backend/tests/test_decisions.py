"""Tests for decision management, validation, chronological history, and safe CSV export."""

from __future__ import annotations

import csv
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.database.session import Base, create_session_factory, get_db
from app.main import app


@pytest.fixture()
def client(tmp_path: Path):
    db_path = tmp_path / "test_decisions.db"
    engine, TestingSessionLocal = create_session_factory(f"sqlite:///{db_path.as_posix()}")
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


def test_decision_validation_rules(client: TestClient) -> None:
    # Decline without reason -> 422
    resp = client.post(
        "/api/decisions",
        json={"application_id": "APP-52884", "decision": "decline", "reason": "   ", "staff_note": ""},
    )
    assert resp.status_code == 422

    # Ask more info without reason -> 422
    resp2 = client.post(
        "/api/decisions",
        json={"application_id": "APP-52884", "decision": "ask_more_info", "reason": "", "staff_note": ""},
    )
    assert resp2.status_code == 422

    # Unknown application -> 404
    resp3 = client.post(
        "/api/decisions",
        json={"application_id": "APP-UNKNOWN", "decision": "book_induction", "reason": "", "staff_note": "ok"},
    )
    assert resp3.status_code == 404


def test_decision_history_and_csv_export_formula_safety(client: TestClient) -> None:
    # 1. Record ask_more_info with spreadsheet formula payload to test CSV sanitization
    r1 = client.post(
        "/api/decisions",
        json={
            "application_id": "APP-52884",
            "decision": "ask_more_info",
            "reason": "=CMD('calc')",
            "staff_note": "+1+1 check slots",
        },
    )
    assert r1.status_code == 201

    # 2. Record updated decision: book_induction (preserves previous record!)
    r2 = client.post(
        "/api/decisions",
        json={
            "application_id": "APP-52884",
            "decision": "book_induction",
            "reason": "",
            "staff_note": "Booked for Saturday 14:00",
        },
    )
    assert r2.status_code == 201

    # 3. Record decline on another application
    r3 = client.post(
        "/api/decisions",
        json={
            "application_id": "APP-89616",
            "decision": "decline",
            "reason": "Laser cutter is closed until 2027-02-15",
            "staff_note": "@SUM(A1:A2)",
        },
    )
    assert r3.status_code == 201

    # Verify history preserves both entries for APP-52884 (newest first)
    hist_resp = client.get("/api/decisions/APP-52884/history")
    assert hist_resp.status_code == 200
    history = hist_resp.json()
    assert len(history) == 2
    assert history[0]["decision"] == "book_induction"
    assert history[1]["decision"] == "ask_more_info"

    # Verify application detail reflects latest decision + full history, while AI draft remains clean
    detail = client.get("/api/applications/APP-52884").json()
    assert detail["latest_decision"]["decision"] == "book_induction"
    assert len(detail["decision_history"]) == 2
    assert "decision" not in detail["draft"]

    # Verify filter by decision works
    filtered = client.get("/api/applications?decision=book_induction").json()
    assert filtered["total"] == 1
    assert filtered["items"][0]["application_id"] == "APP-52884"

    # Verify CSV export
    export_resp = client.get("/api/decisions/export")
    assert export_resp.status_code == 200
    assert 'filename="decisions.csv"' in export_resp.headers["content-disposition"]

    rows = list(csv.DictReader(io.StringIO(export_resp.text)))
    assert len(rows) == 3
    assert rows[0]["reason"] == "'=CMD('calc')"
    assert rows[0]["staff_note"] == "'+1+1 check slots"
    assert rows[0]["is_current"] == "false"
    assert rows[1]["is_current"] == "true"
    assert rows[2]["staff_note"] == "'@SUM(A1:A2)"
