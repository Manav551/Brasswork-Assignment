"""API tests for review dashboard endpoints (applications, rules, drafts, analytics, pipeline)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.database.session import Base, create_session_factory, get_db
from app.main import app


@pytest.fixture()
def client(tmp_path: Path):
    db_path = tmp_path / "test_review.db"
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


def test_health_and_overview(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    ov = client.get("/api/analytics/overview")
    assert ov.status_code == 200
    body = ov.json()
    assert body["current_applications"] == 205
    assert body["rejected_count"] == 3
    assert body["superseded_count"] == 1
    assert len(body["applications_by_area"]) >= 6


def test_applications_search_filters_and_detail(client: TestClient) -> None:
    # Search by ID
    res = client.get("/api/applications?search=APP-45073")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert data["items"][0]["application_id"] == "APP-45073"

    # Filter by area=LASER
    laser = client.get("/api/applications?area=LASER")
    assert laser.status_code == 200
    assert laser.json()["total"] == 1
    assert laser.json()["items"][0]["overall_rule_status"] == "fail"

    # Filter by rule_result=unclear
    unclear = client.get("/api/applications?rule_result=unclear")
    assert unclear.status_code == 200
    assert unclear.json()["total"] >= 2

    # Detail view
    detail = client.get("/api/applications/APP-62005")
    assert detail.status_code == 200
    d = detail.json()
    assert d["application"]["application_id"] == "APP-62005"
    assert d["draft"]["needs_review"] is True
    assert len(d["rule_checks"]) == 4

    # Sub-endpoints
    assert client.get("/api/applications/APP-62005/rules").status_code == 200
    assert client.get("/api/applications/APP-62005/draft").status_code == 200
    assert client.get("/api/applications/APP-DOES-NOT-EXIST").status_code == 404
