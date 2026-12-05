"""Command-line entrypoint for the Brasswork Makerspace processing pipeline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.pipeline import run_pipeline  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Brasswork Makerspace application ingestion, rules, and draft pipeline."
    )
    parser.add_argument(
        "--input",
        required=True,
        type=Path,
        help="Input directory containing applications.jsonl and areas.json",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Output directory for generated CSV and JSONL files",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Run in offline mode with deterministic drafting and zero network calls",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv(REPO_ROOT / ".env", override=False)
    args = build_parser().parse_args(argv)
    summary = run_pipeline(input_dir=args.input, output_dir=args.output, offline=args.offline)
    print(
        f"Pipeline completed: total_lines={summary.total_lines}, "
        f"current={summary.current_applications}, rejected={summary.rejected_count}, "
        f"superseded={summary.superseded_count}, rule_checks={summary.rule_check_rows}, "
        f"drafts={summary.drafts_generated}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
