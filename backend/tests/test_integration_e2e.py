"""End-to-end integration tests: JSONL -> pipeline -> FastAPI -> decisions -> CSV -> evaluator."""

from __future__ import annotations

import csv
import io
import json
import shutil
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from app.core.evaluator import evaluate_drafting, render_eval_markdown
from app.core.pipeline import run_pipeline
from app.database.session import Base, create_session_factory, get_db
from app.main import app
from app.services.dataset_store import DatasetStore
from app.services.llm_service import LLMClient

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_full_workflow_pipeline_to_api_and_decisions(tmp_path: Path, monkeypatch) -> None:
    data_dir = tmp_path / "data"
    output_dir = tmp_path / "output"
    data_dir.mkdir()
    shutil.copyfile(REPO_ROOT / "data" / "areas.json", data_dir / "areas.json")

    records = [
        {
            "application_id": "APP-E2E-1",
            "submitted_at": "2026-11-10T10:00:00+05:30",
            "channel": "web",
            "applicant": {
                "name": "Priya Nair",
                "email": "priya@example.org",
                "phone": "7000011122",
                "date_of_birth": "1996-03-14",
            },
            "guardian": None,
            "requested_areas": ["WOOD"],
            "availability": {
                "timezone": "Asia/Kolkata",
                "windows": [{"day": "Sat", "from": "10:00", "to": "12:30"}],
                "notes": "",
            },
            "experience": "I did carpentry in school.",
            "project_idea": "A wooden bookshelf.",
            "inductions": [],
        },
        {
            "application_id": "APP-E2E-DUP-OLD",
            "submitted_at": "2026-11-01T10:00:00+05:30",
            "channel": "paper",
            "applicant": {
                "name": "Priya Nair",
                "email": "PRIYA@example.org",
                "phone": "+91 70000 11122",
                "date_of_birth": "1996-03-14",
            },
            "guardian": None,
            "requested_areas": ["WOOD"],
            "availability": {"timezone": "Asia/Kolkata", "windows": [], "notes": ""},
            "experience": "Old note",
            "project_idea": "Old project",
            "inductions": [],
        },
        '{"application_id": "APP-E2E-BAD", "broken": ',
    ]

    with (data_dir / "applications.jsonl").open("w", encoding="utf-8") as handle:
        for item in records:
            handle.write((json.dumps(item) if isinstance(item, dict) else item) + "\n")

    summary = run_pipeline(input_dir=data_dir, output_dir=output_dir, offline=True)
    assert summary.total_lines == 3
    assert summary.rejected_count == 1
    assert summary.superseded_count == 1
    assert summary.current_applications == 1
    assert summary.rule_check_rows == 4
    assert summary.drafts_generated == 1

    # Wire isolated DatasetStore & SQLite DB into FastAPI app
    isolated_store = DatasetStore(data_dir=data_dir, output_dir=output_dir)
    monkeypatch.setattr("app.api.applications.get_dataset_store", lambda: isolated_store)
    monkeypatch.setattr("app.api.analytics.get_dataset_store", lambda: isolated_store)
    monkeypatch.setattr("app.api.decisions.get_dataset_store", lambda: isolated_store)
    monkeypatch.setattr("app.api.exports.get_dataset_store", lambda: isolated_store)
    monkeypatch.setattr("app.api.pipeline.get_dataset_store", lambda: isolated_store)
    monkeypatch.setattr("app.main.get_dataset_store", lambda: isolated_store)

    db_path = tmp_path / "e2e.db"
    engine, TestingSessionLocal = create_session_factory(f"sqlite:///{db_path.as_posix()}")
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            ov_before = client.get("/api/analytics/overview").json()
            assert ov_before["current_applications"] == 1
            assert ov_before["decisions_recorded_count"] == 0
            assert ov_before["awaiting_decision_count"] == 1

            # Record decision
            res = client.post(
                "/api/decisions",
                json={
                    "application_id": "APP-E2E-1",
                    "decision": "book_induction",
                    "reason": "",
                    "staff_note": "Scheduled for Sat 10:00",
                },
            )
            assert res.status_code == 201

            ov_after = client.get("/api/analytics/overview").json()
            assert ov_after["decisions_recorded_count"] == 1
            assert ov_after["awaiting_decision_count"] == 0

            csv_resp = client.get("/api/decisions/export")
            rows = list(csv.DictReader(io.StringIO(csv_resp.text)))
            assert len(rows) == 1
            assert rows[0]["application_id"] == "APP-E2E-1"
            assert rows[0]["decision"] == "book_induction"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_evaluator_offline_and_mocked_llm() -> None:
    sample_path = REPO_ROOT / "data" / "labelled_sample.jsonl"
    offline_res = evaluate_drafting(input_path=sample_path, offline=True, runs=2)
    assert offline_res.sample_count == 30
    assert offline_res.consistency_tag_agreement == 1.0
    md = render_eval_markdown(offline_res)
    assert "Brasswork Makerspace" in md
    assert "Confusion Matrix" in md

    # Mocked LLM evaluation pass
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "application_id": "S01",
                                    "tags": ["repair"],
                                    "summary": "Mocked LLM summary.",
                                    "suggested_areas": [],
                                    "evidence": [],
                                    "questions_for_staff": [],
                                    "needs_review": False,
                                    "review_reasons": [],
                                }
                            )
                        }
                    }
                ]
            },
        )

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    mock_client = LLMClient(
        base_url="https://api.example.com/v1",
        model="mock-eval-model",
        api_key="test-key",
        http_client=http_client,
    )
    llm_res = evaluate_drafting(input_path=sample_path, offline=False, runs=1, llm_client=mock_client)
    assert llm_res.mode == "hosted/local-llm"
    assert llm_res.model == "mock-eval-model"
    assert llm_res.sample_count == 30
