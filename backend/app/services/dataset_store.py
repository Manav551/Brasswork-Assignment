"""In-memory indexed view of supplied data and pipeline output artifacts."""

from __future__ import annotations

import csv
import json
import threading
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.core.deduplicator import deduplicate_applications
from app.core.pipeline import PipelineSummary, run_pipeline
from app.core.rules_engine import AreasCatalog, load_areas_catalog
from app.core.validator import ingest_applications_jsonl
from app.schemas.api import RuleCheckItem
from app.schemas.draft import ApplicationDraft


@dataclass
class DatasetSnapshot:
    """Loaded snapshot of applications, rules, drafts, rejected, and superseded rows."""

    areas_catalog: AreasCatalog
    applications: dict[str, dict[str, Any]]
    application_order: list[str]
    rule_checks_by_app: dict[str, list[RuleCheckItem]]
    all_rule_checks: list[RuleCheckItem]
    drafts_by_app: dict[str, ApplicationDraft]
    rejected_records: list[dict[str, Any]]
    superseded_records: list[dict[str, Any]]
    total_lines: int
    valid_lines: int
    last_run_at: str | None


class DatasetStore:
    """Thread-safe loader and manager for pipeline outputs."""

    def __init__(self, data_dir: Path | None = None, output_dir: Path | None = None) -> None:
        settings = get_settings()
        self.data_dir = data_dir or settings.data_dir
        self.output_dir = output_dir or settings.output_dir
        self._lock = threading.Lock()
        self._snapshot: DatasetSnapshot | None = None
        self._last_summary: PipelineSummary | None = None
        self._last_offline: bool = True

    def _outputs_exist(self) -> bool:
        required = ("rejected.csv", "superseded.csv", "rule_checks.csv", "drafts.jsonl")
        return all((self.output_dir / name).exists() for name in required)

    def ensure_loaded(self) -> DatasetSnapshot:
        with self._lock:
            if self._snapshot is None:
                if not self._outputs_exist():
                    self._last_summary = run_pipeline(
                        input_dir=self.data_dir,
                        output_dir=self.output_dir,
                        offline=True,
                    )
                    self._last_offline = True
                self._snapshot = self._load_from_disk()
            return self._snapshot

    def reload(self) -> DatasetSnapshot:
        with self._lock:
            self._snapshot = self._load_from_disk()
            return self._snapshot

    def run_and_reload(self, offline: bool = True) -> DatasetSnapshot:
        with self._lock:
            self._last_summary = run_pipeline(
                input_dir=self.data_dir,
                output_dir=self.output_dir,
                offline=offline,
            )
            self._last_offline = offline
            self._snapshot = self._load_from_disk()
            return self._snapshot

    def _load_from_disk(self) -> DatasetSnapshot:
        areas_catalog = load_areas_catalog(self.data_dir / "areas.json")
        valid_records, rejected_ingested = ingest_applications_jsonl(self.data_dir / "applications.jsonl")
        current_records, superseded_ingested = deduplicate_applications(valid_records)
        total_lines = len(valid_records) + len(rejected_ingested)

        applications: dict[str, dict[str, Any]] = {}
        order: list[str] = []
        for rec in current_records:
            app_id = str(rec.data["application_id"]).strip()
            applications[app_id] = rec.data
            order.append(app_id)

        rejected_records: list[dict[str, Any]] = []
        rej_path = self.output_dir / "rejected.csv"
        if rej_path.exists():
            with rej_path.open("r", encoding="utf-8", newline="") as handle:
                for row in csv.DictReader(handle):
                    rejected_records.append(dict(row))

        superseded_records: list[dict[str, Any]] = []
        sup_path = self.output_dir / "superseded.csv"
        if sup_path.exists():
            with sup_path.open("r", encoding="utf-8", newline="") as handle:
                for row in csv.DictReader(handle):
                    superseded_records.append(dict(row))

        rule_checks_by_app: dict[str, list[RuleCheckItem]] = defaultdict(list)
        all_rule_checks: list[RuleCheckItem] = []
        rc_path = self.output_dir / "rule_checks.csv"
        if rc_path.exists():
            with rc_path.open("r", encoding="utf-8", newline="") as handle:
                for row in csv.DictReader(handle):
                    item = RuleCheckItem(
                        application_id=row["application_id"],
                        area_id=row["area_id"],
                        check=row["check"],
                        result=row["result"],  # type: ignore[arg-type]
                        detail=row["detail"],
                    )
                    rule_checks_by_app[item.application_id].append(item)
                    all_rule_checks.append(item)

        drafts_by_app: dict[str, ApplicationDraft] = {}
        drafts_path = self.output_dir / "drafts.jsonl"
        if drafts_path.exists():
            with drafts_path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    draft = ApplicationDraft.model_validate_json(stripped)
                    drafts_by_app[draft.application_id] = draft

        last_run_at: str | None = None
        if drafts_path.exists():
            mtime = drafts_path.stat().st_mtime
            last_run_at = datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat()

        return DatasetSnapshot(
            areas_catalog=areas_catalog,
            applications=applications,
            application_order=order,
            rule_checks_by_app=dict(rule_checks_by_app),
            all_rule_checks=all_rule_checks,
            drafts_by_app=drafts_by_app,
            rejected_records=rejected_records,
            superseded_records=superseded_records,
            total_lines=total_lines,
            valid_lines=len(current_records) + len(superseded_ingested),
            last_run_at=last_run_at,
        )


_default_store: DatasetStore | None = None


def get_dataset_store() -> DatasetStore:
    """Return the singleton DatasetStore instance."""
    global _default_store
    if _default_store is None:
        _default_store = DatasetStore()
    return _default_store
