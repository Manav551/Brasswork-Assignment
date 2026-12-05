"""Programmatic evaluation of AI/offline drafting against staff-labelled samples."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.schemas.draft import ALLOWED_TAGS
from app.services.draft_service import draft_single_application
from app.services.llm_service import LLMClient


@dataclass(slots=True)
class EvaluationResult:
    """Structured metrics calculated programmatically from labelled_sample.jsonl."""

    mode: str
    model: str
    sample_count: int
    runs: int
    exact_tag_match_count: int
    exact_tag_match_rate: float
    micro_precision: float
    micro_recall: float
    micro_f1: float
    per_tag_metrics: list[dict[str, Any]]
    needs_review_accuracy: float
    needs_review_precision: float
    needs_review_recall: float
    needs_review_f1: float
    confusion_matrix: dict[str, int]
    tag_errors: list[dict[str, Any]]
    needs_review_errors: list[dict[str, Any]]
    consistency_tag_agreement: float
    consistency_review_agreement: float
    avg_latency_ms: float
    min_latency_ms: float
    max_latency_ms: float


def _safe_div(num: float, den: float) -> float:
    return num / den if den > 0 else 0.0


def _compute_f1(p: float, r: float) -> float:
    return (2 * p * r / (p + r)) if (p + r) > 0 else 0.0


def load_labelled_samples(path: Path) -> list[dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if stripped:
                samples.append(json.loads(stripped))
    return samples


def evaluate_drafting(
    input_path: Path,
    offline: bool | None = None,
    runs: int = 3,
    llm_client: LLMClient | None = None,
) -> EvaluationResult:
    """Run drafting across labelled_sample.jsonl and compute all metrics programmatically."""
    samples = load_labelled_samples(input_path)
    settings = get_settings()

    if offline is None:
        use_offline = not (settings.llm_base_url and settings.llm_model)
    else:
        use_offline = offline

    active_client = None if use_offline else (llm_client or LLMClient())
    if active_client is not None:
        active_client.validate_config()

    mode_label = "offline" if use_offline else "hosted/local-llm"
    model_label = "" if use_offline else (active_client.model if active_client else settings.llm_model)

    effective_runs = max(1, runs)
    all_runs_drafts: list[list[Any]] = []
    latencies_ms: list[float] = []

    for _ in range(effective_runs):
        run_drafts = []
        for sample in samples:
            app_payload = {
                "application_id": sample["sample_id"],
                "experience": sample.get("experience", ""),
                "project_idea": sample.get("project_idea", ""),
                "requested_areas": [],
                "availability": {"timezone": "Asia/Kolkata", "windows": [], "notes": ""},
            }
            t0 = time.perf_counter()
            draft = draft_single_application(
                app_payload,
                catalog=None,
                rule_checks=None,
                offline=use_offline,
                llm_client=active_client,
                fallback_on_transient_error=True,
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            latencies_ms.append(elapsed_ms)
            run_drafts.append(draft)
        all_runs_drafts.append(run_drafts)

    primary_drafts = all_runs_drafts[0]

    # Tag metrics (from primary run)
    exact_matches = 0
    total_tp = 0
    total_fp = 0
    total_fn = 0

    tag_tp = {t: 0 for t in ALLOWED_TAGS}
    tag_fp = {t: 0 for t in ALLOWED_TAGS}
    tag_fn = {t: 0 for t in ALLOWED_TAGS}
    tag_support = {t: 0 for t in ALLOWED_TAGS}

    tag_errors: list[dict[str, Any]] = []

    # Needs-review metrics
    nr_tp = nr_fp = nr_fn = nr_tn = 0
    nr_errors: list[dict[str, Any]] = []

    for sample, draft in zip(samples, primary_drafts):
        exp_tags = set(sample.get("expected_tags") or [])
        pred_tags = set(draft.tags)

        if exp_tags == pred_tags:
            exact_matches += 1
        else:
            tag_errors.append(
                {
                    "sample_id": sample["sample_id"],
                    "expected_tags": sorted(exp_tags),
                    "predicted_tags": sorted(pred_tags),
                    "missing_tags": sorted(exp_tags - pred_tags),
                    "extra_tags": sorted(pred_tags - exp_tags),
                    "experience": sample.get("experience", ""),
                    "project_idea": sample.get("project_idea", ""),
                }
            )

        for t in ALLOWED_TAGS:
            in_exp = t in exp_tags
            in_pred = t in pred_tags
            if in_exp:
                tag_support[t] += 1
            if in_exp and in_pred:
                tag_tp[t] += 1
                total_tp += 1
            elif not in_exp and in_pred:
                tag_fp[t] += 1
                total_fp += 1
            elif in_exp and not in_pred:
                tag_fn[t] += 1
                total_fn += 1

        exp_nr = bool(sample.get("expected_needs_review"))
        pred_nr = bool(draft.needs_review)
        if exp_nr and pred_nr:
            nr_tp += 1
        elif not exp_nr and pred_nr:
            nr_fp += 1
            nr_errors.append(
                {
                    "sample_id": sample["sample_id"],
                    "expected": exp_nr,
                    "predicted": pred_nr,
                    "review_reasons": draft.review_reasons,
                    "experience": sample.get("experience", ""),
                    "project_idea": sample.get("project_idea", ""),
                }
            )
        elif exp_nr and not pred_nr:
            nr_fn += 1
            nr_errors.append(
                {
                    "sample_id": sample["sample_id"],
                    "expected": exp_nr,
                    "predicted": pred_nr,
                    "review_reasons": draft.review_reasons,
                    "experience": sample.get("experience", ""),
                    "project_idea": sample.get("project_idea", ""),
                }
            )
        else:
            nr_tn += 1

    micro_p = _safe_div(total_tp, total_tp + total_fp)
    micro_r = _safe_div(total_tp, total_tp + total_fn)
    micro_f1 = _compute_f1(micro_p, micro_r)

    per_tag_metrics: list[dict[str, Any]] = []
    for t in ALLOWED_TAGS:
        p = _safe_div(tag_tp[t], tag_tp[t] + tag_fp[t])
        r = _safe_div(tag_tp[t], tag_tp[t] + tag_fn[t])
        f1 = _compute_f1(p, r)
        per_tag_metrics.append(
            {
                "tag": t,
                "support": tag_support[t],
                "tp": tag_tp[t],
                "fp": tag_fp[t],
                "fn": tag_fn[t],
                "precision": p,
                "recall": r,
                "f1": f1,
            }
        )

    nr_acc = _safe_div(nr_tp + nr_tn, len(samples))
    nr_p = _safe_div(nr_tp, nr_tp + nr_fp)
    nr_r = _safe_div(nr_tp, nr_tp + nr_fn)
    nr_f1 = _compute_f1(nr_p, nr_r)

    # Consistency across runs
    if effective_runs > 1 and samples:
        consistent_tags = 0
        consistent_nr = 0
        for idx in range(len(samples)):
            tag_sets = {frozenset(run[idx].tags) for run in all_runs_drafts}
            nr_vals = {bool(run[idx].needs_review) for run in all_runs_drafts}
            if len(tag_sets) == 1:
                consistent_tags += 1
            if len(nr_vals) == 1:
                consistent_nr += 1
        tag_consistency = consistent_tags / len(samples)
        nr_consistency = consistent_nr / len(samples)
    else:
        tag_consistency = 1.0
        nr_consistency = 1.0

    avg_lat = sum(latencies_ms) / len(latencies_ms) if latencies_ms else 0.0
    min_lat = min(latencies_ms) if latencies_ms else 0.0
    max_lat = max(latencies_ms) if latencies_ms else 0.0

    return EvaluationResult(
        mode=mode_label,
        model=model_label,
        sample_count=len(samples),
        runs=effective_runs,
        exact_tag_match_count=exact_matches,
        exact_tag_match_rate=_safe_div(exact_matches, len(samples)),
        micro_precision=micro_p,
        micro_recall=micro_r,
        micro_f1=micro_f1,
        per_tag_metrics=per_tag_metrics,
        needs_review_accuracy=nr_acc,
        needs_review_precision=nr_p,
        needs_review_recall=nr_r,
        needs_review_f1=nr_f1,
        confusion_matrix={"tp": nr_tp, "fp": nr_fp, "fn": nr_fn, "tn": nr_tn},
        tag_errors=tag_errors,
        needs_review_errors=nr_errors,
        consistency_tag_agreement=tag_consistency,
        consistency_review_agreement=nr_consistency,
        avg_latency_ms=avg_lat,
        min_latency_ms=min_lat,
        max_latency_ms=max_lat,
    )


def render_eval_markdown(res: EvaluationResult) -> str:
    """Format programmatically computed EvaluationResult into output/eval.md."""
    now_iso = datetime.now(timezone.utc).isoformat()
    model_desc = res.model if res.model else "(none - deterministic offline fallback)"

    lines = [
        "# Brasswork Makerspace — Drafting Evaluation Report",
        "",
        f"- **Generated at (UTC):** `{now_iso}`",
        f"- **Evaluation Mode:** `{res.mode}`",
        f"- **Model:** `{model_desc}`",
        f"- **Samples Evaluated:** `{res.sample_count}`",
        f"- **Consistency Runs:** `{res.runs}`",
        "",
        "## 1. Tag Performance",
        "",
        f"- **Exact Tag-Set Match:** {res.exact_tag_match_count}/{res.sample_count} ({res.exact_tag_match_rate * 100:.1f}%)",
        f"- **Micro Precision:** {res.micro_precision:.3f}",
        f"- **Micro Recall:** {res.micro_recall:.3f}",
        f"- **Micro F1 Score:** {res.micro_f1:.3f}",
        "",
        "### Per-Tag Breakdown",
        "",
        "| Tag | Support | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in res.per_tag_metrics:
        lines.append(
            f"| `{row['tag']}` | {row['support']} | {row['tp']} | {row['fp']} | {row['fn']} | "
            f"{row['precision']:.3f} | {row['recall']:.3f} | {row['f1']:.3f} |"
        )

    cm = res.confusion_matrix
    lines.extend(
        [
            "",
            "## 2. Needs-Review Flag Performance",
            "",
            f"- **Accuracy:** {res.needs_review_accuracy * 100:.1f}%",
            f"- **Precision:** {res.needs_review_precision:.3f}",
            f"- **Recall:** {res.needs_review_recall:.3f}",
            f"- **F1 Score:** {res.needs_review_f1:.3f}",
            "",
            "### Confusion Matrix",
            "",
            "| | Predicted: Review (`true`) | Predicted: Standard (`false`) |",
            "| --- | ---: | ---: |",
            f"| **Expected: Review (`true`)** | {cm['tp']} (TP) | {cm['fn']} (FN) |",
            f"| **Expected: Standard (`false`)** | {cm['fp']} (FP) | {cm['tn']} (TN) |",
            "",
            "## 3. Consistency & Latency",
            "",
            f"- **Cross-Run Tag-Set Agreement ({res.runs} runs):** {res.consistency_tag_agreement * 100:.1f}%",
            f"- **Cross-Run Needs-Review Agreement ({res.runs} runs):** {res.consistency_review_agreement * 100:.1f}%",
            f"- **Average Draft Latency:** {res.avg_latency_ms:.3f} ms",
            f"- **Min / Max Draft Latency:** {res.min_latency_ms:.3f} ms / {res.max_latency_ms:.3f} ms",
            "",
            "## 4. Error Analysis",
            "",
            f"### Tag Mismatches ({len(res.tag_errors)})",
            "",
        ]
    )

    if not res.tag_errors:
        lines.append("No tag mismatches on the labelled sample.")
    else:
        for err in res.tag_errors:
            lines.append(
                f"- **{err['sample_id']}**: expected `{err['expected_tags']}`, predicted `{err['predicted_tags']}` "
                f"(missing={err['missing_tags']}, extra={err['extra_tags']}) — "
                f"exp: `{err['experience']}` | idea: `{err['project_idea']}`"
            )

    lines.extend(["", f"### Needs-Review Mismatches ({len(res.needs_review_errors)})", ""])
    if not res.needs_review_errors:
        lines.append("No needs-review mismatches on the labelled sample.")
    else:
        for err in res.needs_review_errors:
            lines.append(
                f"- **{err['sample_id']}**: expected `{err['expected']}`, predicted `{err['predicted']}` "
                f"(reasons={err['review_reasons']}) — exp: `{err['experience']}` | idea: `{err['project_idea']}`"
            )

    lines.append("")
    return "\n".join(lines)
