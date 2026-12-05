# Changelog

All notable changes to the Brasswork Makerspace Application Review Platform will be documented in this file.

## [Unreleased]
- Initial repository setup with supplied assignment files, `.gitignore`, and `.env.example`.

## [0.0.1] - feature/data-pipeline
- Added line-by-line JSONL ingestion and independent application validation (`validator.py`).
- Added conservative identity matching and duplicate submission resolution (`deduplicator.py`).
- Added CLI pipeline runner (`scripts/run_pipeline.py`) generating `rejected.csv` and `superseded.csv`.
- Added unit tests for ingestion, validation, zero-width email normalization, and sibling email separation.
