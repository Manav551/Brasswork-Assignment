"""Coordinator service that selects online LLM drafting or offline fallback."""

from __future__ import annotations

import logging
from typing import Any

from app.core.rules_engine import AreasCatalog, RuleCheckResult
from app.schemas.draft import ApplicationDraft
from app.services.llm_service import LLMAuthError, LLMClient, LLMConfigError, LLMRequestError
from app.services.offline_service import generate_offline_draft

logger = logging.getLogger(__name__)


def draft_single_application(
    application: dict[str, Any],
    catalog: AreasCatalog | None = None,
    rule_checks: list[RuleCheckResult] | None = None,
    offline: bool = False,
    llm_client: LLMClient | None = None,
    fallback_on_transient_error: bool = True,
) -> ApplicationDraft:
    """Draft reviewer notes for one application using offline or OpenAI-compatible LLM mode."""
    if offline:
        return generate_offline_draft(application, catalog=catalog, rule_checks=rule_checks)

    client = llm_client or LLMClient()
    try:
        return client.draft_application(application, catalog=catalog, rule_checks=rule_checks)
    except (LLMConfigError, LLMAuthError):
        raise
    except LLMRequestError as exc:
        if not fallback_on_transient_error:
            raise
        app_id = application.get("application_id") or application.get("sample_id")
        logger.warning("LLM drafting failed for %s (%s); falling back to offline drafter.", app_id, exc)
        return generate_offline_draft(application, catalog=catalog, rule_checks=rule_checks)
