"""CLI script to evaluate drafting accuracy, consistency, latency, and errors."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.evaluator import evaluate_drafting, render_eval_markdown  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Evaluate Brasswork Makerspace drafting against labelled_sample.jsonl."
    )
    parser.add_argument(
        "--input",
        required=True,
        type=Path,
        help="Path to labelled_sample.jsonl",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Path to output markdown report (e.g. output/eval.md)",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Force offline deterministic drafting mode (auto-selected if LLM env vars are unset)",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=3,
        help="Number of repeated passes to measure cross-run consistency (default: 3)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv(REPO_ROOT / ".env", override=False)
    args = build_parser().parse_args(argv)
    mode_offline = True if args.offline else None

    result = evaluate_drafting(
        input_path=args.input,
        offline=mode_offline,
        runs=args.runs,
    )
    report = render_eval_markdown(result)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")

    print(
        f"Evaluation complete ({result.mode}): "
        f"exact_tag_match={result.exact_tag_match_count}/{result.sample_count} "
        f"({result.exact_tag_match_rate * 100:.1f}%), "
        f"tag_f1={result.micro_f1:.3f}, "
        f"needs_review_acc={result.needs_review_accuracy * 100:.1f}%, "
        f"avg_latency={result.avg_latency_ms:.2f}ms -> {args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
