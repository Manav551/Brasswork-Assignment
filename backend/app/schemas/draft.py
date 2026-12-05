"""Strict Pydantic schema for AI reviewer drafts (never holds final human decisions)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

ALLOWED_TAGS: tuple[str, ...] = (
    "woodworking",
    "electronics",
    "3d_printing",
    "laser_cutting",
    "textiles",
    "metalwork",
    "software",
    "repair",
)
ALLOWED_TAG_SET = frozenset(ALLOWED_TAGS)

AllowedTag = Literal[
    "woodworking",
    "electronics",
    "3d_printing",
    "laser_cutting",
    "textiles",
    "metalwork",
    "software",
    "repair",
]


class SuggestedArea(BaseModel):
    """Workshop area suggested by the reviewer draft."""

    area_id: str
    reason: str


class EvidenceQuote(BaseModel):
    """Exact verbatim quote copied from an original application field."""

    field: str
    quote: str


class ApplicationDraft(BaseModel):
    """Schema matching the assignment's output/drafts.jsonl specification."""

    application_id: str
    tags: list[AllowedTag] = Field(default_factory=list)
    summary: str
    suggested_areas: list[SuggestedArea] = Field(default_factory=list)
    evidence: list[EvidenceQuote] = Field(default_factory=list)
    questions_for_staff: list[str] = Field(default_factory=list)
    needs_review: bool
    review_reasons: list[str] = Field(default_factory=list)
    drafted_by: Literal["llm", "offline"]
    model: str

    @field_validator("tags", mode="before")
    @classmethod
    def filter_supported_tags(cls, value: object) -> list[str]:
        if not isinstance(value, list):
            return []
        seen: set[str] = set()
        cleaned: list[str] = []
        for item in value:
            if isinstance(item, str):
                tag = item.strip().lower()
                if tag in ALLOWED_TAG_SET and tag not in seen:
                    seen.add(tag)
                    cleaned.append(tag)
        return cleaned
