# Changelog

All notable changes to the Brasswork Makerspace AI-Assisted Application Review Platform are documented in this file.

## [Unreleased]

- Added `LLM_REQUEST_DELAY_SECONDS` environment setting (default `0.0`) in `backend/app/config.py` and request pacing plus `HTTP 429` `Retry-After` retry handling (`llm_max_rate_limit_retries=5`) in `backend/app/services/llm_service.py`, with unit tests in `backend/tests/test_ai_drafting.py`.
- Updated `output/drafts.jsonl` from an online pipeline run using `gemini-3.5-flash-lite` (`194` `llm` drafts and `11` explicitly labelled `offline` fallback drafts due to upstream `HTTP 503` errors; `output/eval.md` remains the deterministic offline evaluation report).
- Updated `README.md` with `gemini-3.5-flash-lite` pipeline output attribution vs. offline `output/eval.md`, corrected `0.414 ms` evaluation latency, `SidebarShell.tsx` path (`frontend/components/layout/SidebarShell.tsx`), `LLM_REQUEST_DELAY_SECONDS` / `HTTP 429` configuration docs, `Releases` (`v0.1`, `v1.0`), and a pending `Demo Video` section.

## [1.0.0] - Final Release (v1.0)

- Added programmatic evaluation module and CLI (`evaluator.py`, `scripts/evaluate.py`) producing `output/eval.md` with tag metrics, needs-review confusion matrix, error analysis, cross-run consistency, and latency.
- Added end-to-end integration tests (`test_integration_e2e.py`) covering pipeline → FastAPI → SQLite decision history → CSV export → evaluation.
- Added one-command startup scripts (`run.sh`, `run.ps1`, `docker-compose.yml`).
- Completed project documentation: `README.md`, `DESIGN.md` (maximum 2 pages), and `AI_LOG.md`.

## [0.3.0] - Decision Management

- Added append-only human decision persistence (`models/decision.py`, `api/decisions.py`) supporting `book_induction`, `ask_more_info`, and `decline`.
- Added strict validation requiring reasons for `decline` and `ask_more_info`, plus chronological history endpoint (`/api/decisions/{id}/history`).
- Added formula-injection-safe CSV export (`GET /api/decisions/export` → `decisions.csv`).
- Added Human Staff Decision panel with confirmation modal and decision history timeline to Application Detail view (`DecisionPanel.tsx`).

## [0.2.0] - Review Dashboard

- Built FastAPI REST backend (`main.py`, `api/applications.py`, `api/analytics.py`, `api/pipeline.py`, `services/dataset_store.py`) with CORS, pagination, search/filtering, and Swagger documentation.
- Built Next.js, TypeScript, Tailwind CSS, and Recharts review web application with navigation across Overview, Applications, Rule Checks, AI Insights, Decisions, Analytics, and Settings.
- Implemented separated Application Detail views: Original Application, Deterministic Rule Results, and clearly labelled AI-Generated Reviewer Draft.

## [0.1.0] - LLM Integration (v0.1 Release Milestone)

- Added strict Pydantic `ApplicationDraft` schema with allowed-tags filtering (`schemas/draft.py`).
- Added prompt-injection detection, non-English detection, PII-free prompt builder, and verbatim evidence verification (`draft_guardrails.py`).
- Added deterministic offline reviewer draft generator with zero network calls (`offline_service.py`).
- Added OpenAI-compatible Chat Completions client with retries, `response_format` fallback, and timeout handling (`llm_service.py`).
- Completed end-to-end offline CLI pipeline generating `rejected.csv`, `superseded.csv`, `rule_checks.csv`, and `drafts.jsonl`.

## [0.0.2] - Deterministic Rules Engine

- Added deterministic workshop rules engine (`rules_engine.py`) checking `area_open`, `age` and guardian threshold against `2026-12-01`, 12-month `induction` validity, and `zoneinfo`-converted `availability` overlap (minimum 60 minutes).
- Updated `pipeline.py` to generate `output/rule_checks.csv` (962 rows across 205 current applications).
- Added unit tests for closed/unknown areas, guardian/age boundaries, induction expiration, DST transitions, and overnight availability windows.

## [0.0.1] - Data Pipeline and Initial Repository Setup

- Added initial repository structure with supplied assignment files, `.gitignore`, and `.env.example`.
- Added line-by-line JSONL ingestion and independent application validation (`validator.py`).
- Added conservative identity matching and duplicate submission resolution (`deduplicator.py`).
- Added CLI pipeline runner (`scripts/run_pipeline.py`) generating `rejected.csv` and `superseded.csv`.
- Added unit tests for ingestion, validation, zero-width email normalization, and sibling email separation.