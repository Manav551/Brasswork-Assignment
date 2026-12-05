"""Pydantic request/response schemas for the FastAPI REST API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.draft import ApplicationDraft

DecisionType = Literal["book_induction", "ask_more_info", "decline"]


class DecisionCreateRequest(BaseModel):
    """Payload to record a human staff decision (append-only)."""

    application_id: str = Field(min_length=1)
    decision: DecisionType
    reason: str = ""
    staff_note: str = ""

    @model_validator(mode="after")
    def validate_decision_fields(self) -> "DecisionCreateRequest":
        self.application_id = self.application_id.strip()
        self.reason = self.reason.strip()
        self.staff_note = self.staff_note.strip()
        if self.decision == "decline" and not self.reason:
            raise ValueError("A reason is required when declining an application.")
        if self.decision == "ask_more_info" and not self.reason:
            raise ValueError("Please specify the information required from the applicant.")
        return self


class RuleCheckItem(BaseModel):
    """Single deterministic rule check row."""

    application_id: str
    area_id: str
    check: str
    result: Literal["pass", "fail", "unclear"]
    detail: str


class DecisionSummary(BaseModel):
    """Human staff decision record."""

    id: int
    application_id: str
    decision: DecisionType
    reason: str
    staff_note: str
    created_at: datetime


class ApplicationListItem(BaseModel):
    """Summary row for the Applications table."""

    application_id: str
    applicant_name: str
    email: str
    phone: str
    submitted_at: str
    channel: str
    requested_areas: list[str]
    overall_rule_status: Literal["pass", "fail", "unclear"]
    rule_summary: dict[str, int]
    needs_review: bool
    tags: list[str]
    latest_decision: DecisionSummary | None = None


class PaginatedApplicationsResponse(BaseModel):
    """Paginated application list response."""

    items: list[ApplicationListItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class ApplicationDetailResponse(BaseModel):
    """Full detail view with separated original application, deterministic rules, AI draft, and decision history."""

    application: dict[str, Any]
    rule_checks: list[RuleCheckItem]
    draft: ApplicationDraft | None = None
    latest_decision: DecisionSummary | None = None
    decision_history: list[DecisionSummary] = Field(default_factory=list)


class RuleChecksExplorerResponse(BaseModel):
    """Filterable rule check rows for the Rule Checks page."""

    items: list[dict[str, Any]]
    total: int


class AreaCount(BaseModel):
    area_id: str
    name: str
    status: str
    capacity: int
    application_count: int
    pass_count: int
    fail_count: int
    unclear_count: int


class OverviewAnalyticsResponse(BaseModel):
    """Live metrics and chart series derived from dataset + decisions database."""

    total_lines: int
    valid_applications: int
    current_applications: int
    rejected_count: int
    superseded_count: int
    needs_review_count: int
    decisions_recorded_count: int
    awaiting_decision_count: int
    applications_by_area: list[AreaCount]
    applications_by_channel: list[dict[str, Any]]
    rule_result_distribution: list[dict[str, Any]]
    tag_distribution: list[dict[str, Any]]
    decision_distribution: list[dict[str, Any]]
    recent_applications: list[ApplicationListItem]
    recent_decisions: list[dict[str, Any]]
    rejected_records: list[dict[str, Any]]
    superseded_records: list[dict[str, Any]]


class PipelineRunRequest(BaseModel):
    offline: bool = True


class PipelineStatusResponse(BaseModel):
    status: str
    offline_mode: bool
    llm_configured: bool
    llm_model: str
    llm_base_url: str
    total_lines: int
    current_applications: int
    rejected_count: int
    superseded_count: int
    rule_check_rows: int
    drafts_count: int
    last_run_at: str | None = None
    areas: list[dict[str, Any]] = Field(default_factory=list)
