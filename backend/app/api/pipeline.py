"""Pipeline control and status endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.config import get_settings
from app.schemas.api import PipelineRunRequest, PipelineStatusResponse
from app.services.dataset_store import get_dataset_store
from app.services.llm_service import LLMAuthError, LLMConfigError

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])


def _build_status() -> PipelineStatusResponse:
    settings = get_settings()
    store = get_dataset_store()
    snapshot = store.ensure_loaded()
    drafted_modes = {d.drafted_by for d in snapshot.drafts_by_app.values()}
    offline_mode = drafted_modes == {"offline"} or not drafted_modes

    areas_list = [
        {
            "area_id": a.area_id,
            "name": a.name,
            "min_age": a.min_age,
            "guardian_below": a.guardian_below,
            "induction": a.induction,
            "open_slots": a.open_slots,
            "capacity": a.capacity,
            "status": a.status,
            "note": a.note,
        }
        for a in snapshot.areas_catalog.areas.values()
    ]

    return PipelineStatusResponse(
        status="ready",
        offline_mode=offline_mode,
        llm_configured=bool(settings.llm_base_url and settings.llm_model),
        llm_model=settings.llm_model,
        llm_base_url=settings.llm_base_url,
        total_lines=snapshot.total_lines,
        current_applications=len(snapshot.application_order),
        rejected_count=len(snapshot.rejected_records),
        superseded_count=len(snapshot.superseded_records),
        rule_check_rows=len(snapshot.all_rule_checks),
        drafts_count=len(snapshot.drafts_by_app),
        last_run_at=snapshot.last_run_at,
        areas=areas_list,
    )


@router.get("/status", response_model=PipelineStatusResponse)
def get_pipeline_status() -> PipelineStatusResponse:
    return _build_status()


@router.post("/run", response_model=PipelineStatusResponse)
def trigger_pipeline_run(body: PipelineRunRequest) -> PipelineStatusResponse:
    store = get_dataset_store()
    try:
        store.run_and_reload(offline=body.offline)
    except (LLMConfigError, LLMAuthError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _build_status()
