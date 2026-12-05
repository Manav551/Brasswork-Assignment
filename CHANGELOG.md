# Changelog

All notable changes to the Brasswork Makerspace Application Review Platform will be documented in this file.

## [Unreleased]
- Initial repository setup with supplied assignment files, `.gitignore`, and `.env.example`.

## [0.0.2] - feature/rules-engine
- Added deterministic workshop rules engine (`rules_engine.py`) checking `area_open`, `age` + guardian threshold against `2026-12-01`, 12-month `induction` validity, and `zoneinfo`-converted `availability` overlap (>= 60 min).
- Updated `pipeline.py` to generate `output/rule_checks.csv` (962 rows across 205 current applications).
- Added unit tests for closed/unknown areas, guardian/age boundaries, induction expiration, DST transitions, and overnight availability windows.

## [0.0.1] - feature/data-pipeline
- Added line-by-line JSONL ingestion and independent application validation (`validator.py`).
- Added conservative identity matching and duplicate submission resolution (`deduplicator.py`).
- Added CLI pipeline runner (`scripts/run_pipeline.py`) generating `rejected.csv` and `superseded.csv`.
- Added unit tests for ingestion, validation, zero-width email normalization, and sibling email separation.
