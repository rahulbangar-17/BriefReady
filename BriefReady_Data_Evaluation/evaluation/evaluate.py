"""CLI entry point for the BriefReady evaluation system.

Usage examples:
    python evaluation/evaluate.py --inspect-dataset
    python evaluation/evaluate.py --create-splits --seed 42
    python evaluation/evaluate.py --predictions sample_data/sample_predictions.json --split validation
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Allow running directly via `python evaluation/evaluate.py` from workspace root
_PACKAGE_ROOT = Path(__file__).resolve().parent.parent
if str(_PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(_PACKAGE_ROOT))

from evaluation.compare_outputs import (  # noqa: E402
    DatasetValidationError,
    PredictionValidationError,
    evaluate_cases,
    generate_splits,
    is_quote_grounded,
    load_dataset,
    load_predictions,
    load_splits,
    save_splits,
)
from evaluation.metrics import aggregate_evaluation_metrics  # noqa: E402


def _format_pct(value: float | None) -> str:
    """Format a 0..1 float as percentage string or N/A."""
    if value is None:
        return "N/A"
    return f"{value * 100:.2f}%"


def _format_num(value: float | None) -> str:
    """Format a float to 4 decimal places or N/A."""
    if value is None:
        return "N/A"
    return f"{value:.4f}"


def render_markdown_report(report: dict[str, Any]) -> str:
    """Generate a human-readable Markdown evaluation summary report."""
    meta = report["metadata"]
    overall = report["summary"]["overall"]
    per_cls = overall["per_class"]
    qg = overall["quote_grounding"]
    fc = overall["false_confirmations"]
    qe = overall["question_evaluation"]
    em = overall["case_exact_match"]

    matching_mode = (
        "strict exact"
        if meta["strict_exact"]
        else f"semantic/token (threshold={meta['similarity_threshold']}, question_threshold={meta['question_threshold']})"
    )
    lines = [
        "# BriefReady Evaluation Report",
        "",
        f"- **Generated (UTC):** {meta['generated_at_utc']}",
        f"- **Dataset:** `{meta['dataset_path']}`",
        f"- **Predictions:** `{meta['predictions_path']}`",
        f"- **Split evaluated:** `{meta['split']}` ({overall['num_cases']} cases)",
        f"- **Matching mode:** {matching_mode}",
        "",
        "## 1. Per-Class Classification Performance",
        "",
        "| Class | TP | FP | FN | Support | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for cls_name in ("confirmed", "unclear", "missing"):
        m = per_cls[cls_name]
        lines.append(
            f"| {cls_name.capitalize()} | {m['tp']} | {m['fp']} | {m['fn']} | {m['support']} | "
            f"{_format_num(m['precision'])} | {_format_num(m['recall'])} | {_format_num(m['f1'])} |"
        )
    lines.extend(
        [
            "",
            f"- **Macro F1:** **{_format_num(overall['macro_f1'])}**",
            "",
            "## 2. Grounding, Safety & Question Quality",
            "",
            "| Metric | Value | Details |",
            "|---|---|---|",
            f"| Quote-grounding validity | {_format_pct(qg['quote_grounding_validity'])} | {qg['valid_quotes']} / {qg['total_predicted_confirmed']} predicted Confirmed items had exact source quotes |",
            f"| False-confirmation rate | {_format_pct(fc['false_confirmation_rate'])} | {fc['total_false_confirmations']} false confirmations (ungrounded only: {fc['ungrounded_only_count']}, unsupported claim: {fc['unsupported_claim_count']}, both: {fc['ungrounded_and_unsupported_count']}) |",
            f"| Missing-info F1 | {_format_num(overall['missing_information_detection']['f1'])} | Precision: {_format_num(overall['missing_information_detection']['precision'])}, Recall: {_format_num(overall['missing_information_detection']['recall'])} |",
            f"| Question relevance rate | {_format_pct(qe['question_relevance_rate'])} | {qe['relevant_questions']} / {qe['total_predicted_questions']} predicted questions address real gaps or expected questions |",
            f"| Expected question recall | {_format_pct(qe['expected_question_recall'])} | {qe['matched_expected_questions']} / {qe['total_expected_questions']} expected questions matched |",
            f"| Gap coverage rate | {_format_pct(qe['gap_coverage_rate'])} | {qe['gaps_addressed']} / {qe['total_gaps']} expected unclear/missing gaps addressed |",
            f"| Case exact match | {_format_pct(em['case_exact_match_rate'])} | {em['exact_match_count']} / {em['num_cases']} cases matched all classes with valid quotes |",
            "",
            "## 3. Breakdown by Difficulty",
            "",
            "| Difficulty | Cases | Macro F1 | Confirmed F1 | Unclear F1 | Missing F1 | False-Conf Rate |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for diff, d_metrics in report["summary"]["by_difficulty"].items():
        d_cls = d_metrics["per_class"]
        lines.append(
            f"| {diff} | {d_metrics['num_cases']} | {_format_num(d_metrics['macro_f1'])} | "
            f"{_format_num(d_cls['confirmed']['f1'])} | {_format_num(d_cls['unclear']['f1'])} | "
            f"{_format_num(d_cls['missing']['f1'])} | {_format_pct(d_metrics['false_confirmations']['false_confirmation_rate'])} |"
        )

    lines.extend(
        [
            "",
            "## 4. Breakdown by Category",
            "",
            "| Category | Cases | Macro F1 | Confirmed F1 | Missing F1 | Quote Validity | False-Conf Rate |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for cat, c_metrics in report["summary"]["by_category"].items():
        c_cls = c_metrics["per_class"]
        lines.append(
            f"| {cat} | {c_metrics['num_cases']} | {_format_num(c_metrics['macro_f1'])} | "
            f"{_format_num(c_cls['confirmed']['f1'])} | {_format_num(c_cls['missing']['f1'])} | "
            f"{_format_pct(c_metrics['quote_grounding']['quote_grounding_validity'])} | "
            f"{_format_pct(c_metrics['false_confirmations']['false_confirmation_rate'])} |"
        )

    # Surface cases with false confirmations
    flagged = [c for c in report["per_case"] if c["false_confirmations"]["total_false_confirmations"] > 0]
    lines.extend(["", "## 5. Flagged False Confirmations", ""])
    if not flagged:
        lines.append("No false confirmations detected in the evaluated cases.")
    else:
        for case in flagged:
            lines.append(f"### {case['case_id']} ({case['category']} / {case['difficulty']})")
            for item in case["details"]["false_confirmation_items"]:
                lines.append(
                    f"- **[{item['failure_type']}]** `{item['requirement']}` — quote: `{item['quote']}`"
                )
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def inspect_dataset_command(dataset_path: Path) -> int:
    """Print dataset statistics and verify gold quote integrity."""
    cases = load_dataset(dataset_path)
    cats = Counter(c.category for c in cases)
    diffs = Counter(c.difficulty for c in cases)
    total_conf = sum(len(c.expected_confirmed) for c in cases)
    total_uncl = sum(len(c.expected_unclear) for c in cases)
    cases_with_uncl = sum(1 for c in cases if c.expected_unclear)
    total_miss = sum(len(c.expected_missing) for c in cases)
    total_ques = sum(len(c.expected_questions) for c in cases)

    bad_gold_quotes: list[tuple[str, str]] = []
    for c in cases:
        for item in c.expected_confirmed:
            if not is_quote_grounded(item["quote"], c.client_message)["exact_match"]:
                bad_gold_quotes.append((c.case_id, item["quote"]))

    print(f"Dataset: {dataset_path}")
    print(f"Total cases: {len(cases)}")
    print(f"Categories ({len(cats)}): {dict(sorted(cats.items()))}")
    print(f"Difficulties: {dict(sorted(diffs.items()))}")
    print(f"Expected Confirmed items: {total_conf}")
    print(f"Expected Unclear items:   {total_uncl} (across {cases_with_uncl} cases)")
    print(f"Expected Missing items:   {total_miss}")
    print(f"Expected Questions:       {total_ques}")
    print(f"Gold quote integrity errors: {len(bad_gold_quotes)}")
    if bad_gold_quotes:
        for cid, q in bad_gold_quotes[:5]:
            print(f"  - {cid}: {q}")
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    """Configure CLI arguments."""
    default_dataset = _PACKAGE_ROOT / "dataset" / "BriefReady_100_Evaluation_Cases.xlsx"
    default_splits = _PACKAGE_ROOT / "dataset" / "splits.json"
    parser = argparse.ArgumentParser(description="BriefReady Evaluation Harness")
    parser.add_argument("--dataset", type=Path, default=default_dataset, help="Path to Excel dataset.")
    parser.add_argument("--splits", type=Path, default=default_splits, help="Path to splits JSON manifest.")
    parser.add_argument("--predictions", type=Path, help="Path to BriefReady AI predictions JSON file.")
    parser.add_argument(
        "--split",
        choices=["all", "dev", "validation", "test"],
        default="all",
        help="Dataset split to evaluate (default: all).",
    )
    parser.add_argument("--output", type=Path, help="Path to save JSON evaluation report.")
    parser.add_argument("--markdown-report", type=Path, help="Path to save Markdown evaluation report.")
    parser.add_argument("--similarity-threshold", type=float, default=0.50, help="Item matching threshold (0-1).")
    parser.add_argument("--question-threshold", type=float, default=0.40, help="Question matching threshold (0-1).")
    parser.add_argument("--strict-exact", action="store_true", help="Require normalized exact string matches.")
    parser.add_argument(
        "--allow-missing-cases",
        action="store_true",
        help="Evaluate only the cases present in predictions instead of requiring full split coverage.",
    )
    parser.add_argument("--inspect-dataset", action="store_true", help="Inspect dataset summary and exit.")
    parser.add_argument("--create-splits", action="store_true", help="Generate reproducible splits.json and exit.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for --create-splits (default: 42).")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Execute CLI evaluation workflow."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    try:
        if args.inspect_dataset:
            return inspect_dataset_command(args.dataset)

        cases = load_dataset(args.dataset)

        if args.create_splits:
            splits_data = generate_splits(cases, seed=args.seed)
            save_splits(splits_data, args.splits)
            print(f"Saved splits to {args.splits} (seed={args.seed}): {splits_data['counts']}")
            return 0

        if not args.predictions:
            parser.error("--predictions is required unless --inspect-dataset or --create-splits is set.")

        if args.split != "all":
            splits_data = load_splits(args.splits)
            allowed_ids = set(splits_data["splits"][args.split])
            selected_cases = [c for c in cases if c.case_id in allowed_ids]
            if args.split == "test":
                print(
                    "[WARNING] Evaluating on held-out 'test' split. "
                    "Do not use test results to tune prompts, rules, or thresholds.",
                    file=sys.stderr,
                )
        else:
            selected_cases = cases

        predictions_by_id = load_predictions(args.predictions)
        case_results = evaluate_cases(
            cases=selected_cases,
            predictions_by_id=predictions_by_id,
            similarity_threshold=args.similarity_threshold,
            question_threshold=args.question_threshold,
            strict_exact=args.strict_exact,
            allow_missing_cases=args.allow_missing_cases,
        )
        summary = aggregate_evaluation_metrics(case_results)

        report = {
            "metadata": {
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "dataset_path": str(args.dataset),
                "predictions_path": str(args.predictions),
                "split": args.split,
                "similarity_threshold": args.similarity_threshold,
                "question_threshold": args.question_threshold,
                "strict_exact": args.strict_exact,
                "allow_missing_cases": args.allow_missing_cases,
            },
            "summary": summary,
            "per_case": case_results,
        }

        results_dir = _PACKAGE_ROOT / "results"
        json_out = args.output or (results_dir / f"evaluation_report_{args.split}.json")
        md_out = args.markdown_report or (results_dir / f"evaluation_report_{args.split}.md")

        json_out.parent.mkdir(parents=True, exist_ok=True)
        md_out.parent.mkdir(parents=True, exist_ok=True)
        json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        md_text = render_markdown_report(report)
        md_out.write_text(md_text, encoding="utf-8")

        overall = summary["overall"]
        print(f"Evaluated {overall['num_cases']} case(s) on split '{args.split}'.")
        print(f"Macro F1:                  {_format_num(overall['macro_f1'])}")
        print(
            f"Confirmed P/R/F1:          {_format_num(overall['per_class']['confirmed']['precision'])} / "
            f"{_format_num(overall['per_class']['confirmed']['recall'])} / "
            f"{_format_num(overall['per_class']['confirmed']['f1'])}"
        )
        print(
            f"Unclear P/R/F1:            {_format_num(overall['per_class']['unclear']['precision'])} / "
            f"{_format_num(overall['per_class']['unclear']['recall'])} / "
            f"{_format_num(overall['per_class']['unclear']['f1'])}"
        )
        print(
            f"Missing P/R/F1:            {_format_num(overall['per_class']['missing']['precision'])} / "
            f"{_format_num(overall['per_class']['missing']['recall'])} / "
            f"{_format_num(overall['per_class']['missing']['f1'])}"
        )
        print(f"Quote-grounding validity:  {_format_pct(overall['quote_grounding']['quote_grounding_validity'])}")
        print(f"False-confirmation rate:   {_format_pct(overall['false_confirmations']['false_confirmation_rate'])}")
        print(f"Question relevance rate:   {_format_pct(overall['question_evaluation']['question_relevance_rate'])}")
        print(f"JSON report written to:    {json_out}")
        print(f"Markdown report written to:{md_out}")
        return 0

    except (FileNotFoundError, DatasetValidationError, PredictionValidationError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
