"""End-to-end data processing pipeline orchestrator."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from app.core.deduplicator import SupersededRecord, deduplicate_applications
from app.core.rules_engine import (
    DEFAULT_REFERENCE_DATE,
    RuleCheckResult,
    evaluate_application_rules,
    load_areas_catalog,
)
from app.core.validator import (
    RejectedApplicationRecord,
    ValidApplicationRecord,
    ingest_applications_jsonl,
)


@dataclass(slots=True)
class PipelineSummary:
    """Counts produced by a pipeline execution."""

    total_lines: int
    valid_lines: int
    rejected_count: int
    superseded_count: int
    current_applications: int
    rule_check_rows: int
    drafts_generated: int


def write_rejected_csv(output_path: Path, rejected: list[RejectedApplicationRecord]) -> None:
    """Write output/rejected.csv with exact columns: line_number,application_id,reason."""
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["line_number", "application_id", "reason"])
        for rec in rejected:
            writer.writerow([rec.line_number, rec.application_id, rec.reason])


def write_superseded_csv(output_path: Path, superseded: list[SupersededRecord]) -> None:
    """Write output/superseded.csv with exact columns: application_id,replaced_by."""
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["application_id", "replaced_by"])
        for rec in superseded:
            writer.writerow([rec.application_id, rec.replaced_by])


def write_rule_checks_csv(output_path: Path, rule_checks: list[RuleCheckResult]) -> None:
    """Write output/rule_checks.csv with exact columns: application_id,area_id,check,result,detail."""
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["application_id", "area_id", "check", "result", "detail"])
        for row in rule_checks:
            writer.writerow([row.application_id, row.area_id, row.check, row.result, row.detail])


def run_ingestion_and_dedup(
    input_dir: Path,
    output_dir: Path,
) -> tuple[list[ValidApplicationRecord], list[RejectedApplicationRecord], list[SupersededRecord], int]:
    """Ingest applications.jsonl, validate lines, deduplicate people, and write CSVs."""
    jsonl_path = input_dir / "applications.jsonl"
    if not jsonl_path.exists():
        raise FileNotFoundError(f"Missing input file: {jsonl_path}")

    output_dir.mkdir(parents=True, exist_ok=True)
    valid_records, rejected_records = ingest_applications_jsonl(jsonl_path)
    total_lines = len(valid_records) + len(rejected_records)
    current_records, superseded_records = deduplicate_applications(valid_records)

    write_rejected_csv(output_dir / "rejected.csv", rejected_records)
    write_superseded_csv(output_dir / "superseded.csv", superseded_records)

    return current_records, rejected_records, superseded_records, total_lines


def run_pipeline(
    input_dir: Path,
    output_dir: Path,
    offline: bool = False,
) -> PipelineSummary:
    """Execute the full Brasswork Makerspace CLI pipeline."""
    areas_path = input_dir / "areas.json"
    if not areas_path.exists():
        raise FileNotFoundError(f"Missing input file: {areas_path}")

    catalog = load_areas_catalog(areas_path)
    current_records, rejected_records, superseded_records, total_lines = run_ingestion_and_dedup(
        input_dir=input_dir,
        output_dir=output_dir,
    )

    rule_checks: list[RuleCheckResult] = []
    for record in current_records:
        rule_checks.extend(
            evaluate_application_rules(
                record.data,
                catalog=catalog,
                reference_date=DEFAULT_REFERENCE_DATE,
            )
        )
    write_rule_checks_csv(output_dir / "rule_checks.csv", rule_checks)

    return PipelineSummary(
        total_lines=total_lines,
        valid_lines=len(current_records) + len(superseded_records),
        rejected_count=len(rejected_records),
        superseded_count=len(superseded_records),
        current_applications=len(current_records),
        rule_check_rows=len(rule_checks),
        drafts_generated=0,
    )
