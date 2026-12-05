# Changelog

All notable changes to the Brasswork Makerspace Application Review Platform will be documented in this file.

## [Unreleased]
- Initial repository setup with supplied assignment files, `.gitignore`, and `.env.example`.

## [1.0.0] - feature/evaluation (v1.0 final release)
- Added programmatic evaluation module and CLI (`evaluator.py`, `scripts/evaluate.py`) producing `output/eval.md` with tag metrics, needs-review confusion matrix, error analysis, cross-run consistency, and latency.
- Added end-to-end integration tests (`test_integration_e2e.py`) covering pipeline -> FastAPI -> SQLite decision history -> CSV export -> evaluation.
- Added one-command startup scripts (`run.sh`, `run.ps1`, `docker-compose.yml`).
- Completed `README.md`, `DESIGN.md` (<= 2 pages), and `AI_LOG.md`.

## [0.3.0] - feature/decision-management
- Added append-only human decision persistence (`models/decision.py`, `api/decisions.py`) supporting `book_induction`, `ask_more_info`, and `decline`.
- Added strict validation requiring reasons for `decline` and `ask_more_info`, plus chronological history endpoint (`/api/decisions/{id}/history`).
- Added formula-injection-safe CSV export (`GET /api/decisions/export` -> `decisions.csv`).
- Added Human Staff Decision panel with confirmation modal and decision history timeline to Application Detail view (`DecisionPanel.tsx`).

## [0.2.0] - feature/review-dashboard
- Built FastAPI REST backend (`main.py`, `api/applications.py`, `api/analytics.py`, `api/pipeline.py`, `services/dataset_store.py`) with CORS, pagination, search/filtering, and Swagger docs.
- Built Next.js + TypeScript + Tailwind CSS + Recharts review web app (`Brasswork | Intelligent Application Review`) with dark sidebar navigation across Overview, Applications, Rule Checks, AI Insights, Decisions, Analytics, and Settings.
- Implemented separated Application Detail views: Original Application, Deterministic Rule Results, and clearly labelled AI-Generated Reviewer Draft.

## [0.1.0] - feature/llm-integration (v0.1 offline pipeline milestone)
- Added strict Pydantic `ApplicationDraft` schema with allowed-tags filtering (`schemas/draft.py`).
- Added prompt-injection detection, non-English detection, PII-free prompt builder, and verbatim evidence verification (`draft_guardrails.py`).
- Added deterministic offline reviewer draft generator with zero network calls (`offline_service.py`).
- Added OpenAI-compatible Chat Completions client with retries, `response_format` fallback, and timeout handling (`llm_service.py`).
- Completed end-to-end offline CLI pipeline generating `rejected.csv`, `superseded.csv`, `rule_checks.csv`, and `drafts.jsonl`.

## [0.0.2] - feature/rules-engine
- Added deterministic workshop rules engine (`rules_engine.py`) checking `area_open`, `age` + guardian threshold against `2026-12-01`, 12-month `induction` validity, and `zoneinfo`-converted `availability` overlap (>= 60 min).
- Updated `pipeline.py` to generate `output/rule_checks.csv` (962 rows across 205 current applications).
- Added unit tests for closed/unknown areas, guardian/age boundaries, induction expiration, DST transitions, and overnight availability windows.

## [0.0.1] - feature/data-pipeline
- Added line-by-line JSONL ingestion and independent application validation (`validator.py`).
- Added conservative identity matching and duplicate submission resolution (`deduplicator.py`).
- Added CLI pipeline runner (`scripts/run_pipeline.py`) generating `rejected.csv` and `superseded.csv`.
- Added unit tests for ingestion, validation, zero-width email normalization, and sibling email separation.
