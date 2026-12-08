"""Metric calculations for BriefReady evaluation.

Implements per-class precision, recall, F1, Macro F1, quote-grounding validity,
false-confirmation rate, missing-information detection metrics, follow-up
question relevance, and case exact-match rate.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ClassMetrics:
    """Precision, recall, F1, and confusion counts for a single label class."""

    tp: int
    fp: int
    fn: int
    precision: float
    recall: float
    f1: float
    support: int

    def to_dict(self) -> dict[str, Any]:
        """Serialize metrics to a JSON-friendly dictionary."""
        return asdict(self)


def safe_divide(numerator: int | float, denominator: int | float) -> float | None:
    """Return numerator / denominator, or None when denominator is zero."""
    if denominator == 0:
        return None
    return numerator / denominator


def compute_prf(tp: int, fp: int, fn: int) -> ClassMetrics:
    """Compute precision, recall, F1, and support from TP/FP/FN counts.

    Uses zero_division=0.0 when TP + FP == 0 or TP + FN == 0.
    """
    if tp < 0 or fp < 0 or fn < 0:
        raise ValueError("TP, FP, and FN counts must be non-negative.")

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    support = tp + fn
    return ClassMetrics(
        tp=tp,
        fp=fp,
        fn=fn,
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1=round(f1, 4),
        support=support,
    )


def compute_macro_f1(class_metrics: list[ClassMetrics]) -> float:
    """Compute the arithmetic mean of per-class F1 scores."""
    if not class_metrics:
        return 0.0
    return round(sum(m.f1 for m in class_metrics) / len(class_metrics), 4)


def compute_quote_grounding_validity(
    valid_grounded_count: int,
    total_predicted_confirmed: int,
) -> float | None:
    """Compute fraction of predicted Confirmed items backed by an exact quote."""
    val = safe_divide(valid_grounded_count, total_predicted_confirmed)
    return round(val, 4) if val is not None else None


def compute_false_confirmation_rate(
    false_confirmed_count: int,
    total_predicted_confirmed: int,
) -> float | None:
    """Compute fraction of predicted Confirmed items that are unsupported or ungrounded."""
    val = safe_divide(false_confirmed_count, total_predicted_confirmed)
    return round(val, 4) if val is not None else None


def compute_question_relevance(
    relevant_questions: int,
    total_predicted_questions: int,
    matched_expected_questions: int,
    total_expected_questions: int,
) -> dict[str, Any]:
    """Compute automated follow-up question relevance and gap-coverage metrics."""
    relevance_rate = safe_divide(relevant_questions, total_predicted_questions)
    expected_recall = safe_divide(matched_expected_questions, total_expected_questions)
    if relevance_rate is not None and expected_recall is not None and (relevance_rate + expected_recall) > 0:
        question_f1 = (2 * relevance_rate * expected_recall) / (relevance_rate + expected_recall)
    else:
        question_f1 = 0.0 if (total_predicted_questions > 0 or total_expected_questions > 0) else None

    return {
        "question_relevance_rate": round(relevance_rate, 4) if relevance_rate is not None else None,
        "expected_question_recall": round(expected_recall, 4) if expected_recall is not None else None,
        "question_f1": round(question_f1, 4) if question_f1 is not None else None,
        "relevant_questions": relevant_questions,
        "total_predicted_questions": total_predicted_questions,
        "matched_expected_questions": matched_expected_questions,
        "total_expected_questions": total_expected_questions,
    }


def _aggregate_subset(case_results: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate metrics across a list of per-case evaluation dictionaries."""
    counts = {
        "confirmed": {"tp": 0, "fp": 0, "fn": 0},
        "unclear": {"tp": 0, "fp": 0, "fn": 0},
        "missing": {"tp": 0, "fp": 0, "fn": 0},
    }
    valid_quotes = 0
    ungrounded_quotes = 0
    total_predicted_confirmed = 0
    false_confirmations = 0
    ungrounded_only_count = 0
    unsupported_claim_count = 0
    ungrounded_and_unsupported_count = 0

    relevant_questions = 0
    total_predicted_questions = 0
    matched_expected_questions = 0
    total_expected_questions = 0
    gaps_addressed = 0
    total_gaps = 0
    case_exact_matches = 0

    for case in case_results:
        for label in ("confirmed", "unclear", "missing"):
            cls_data = case[label]
            counts[label]["tp"] += cls_data["tp"]
            counts[label]["fp"] += cls_data["fp"]
            counts[label]["fn"] += cls_data["fn"]

        q_diag = case["quote_grounding"]
        valid_quotes += q_diag["valid_quotes"]
        ungrounded_quotes += q_diag["ungrounded_quotes"]
        total_predicted_confirmed += q_diag["total_predicted_confirmed"]

        fc_diag = case["false_confirmations"]
        false_confirmations += fc_diag["total_false_confirmations"]
        ungrounded_only_count += fc_diag["ungrounded_only_count"]
        unsupported_claim_count += fc_diag["unsupported_claim_count"]
        ungrounded_and_unsupported_count += fc_diag["ungrounded_and_unsupported_count"]

        ques_diag = case["questions"]
        relevant_questions += ques_diag["relevant_questions"]
        total_predicted_questions += ques_diag["total_predicted_questions"]
        matched_expected_questions += ques_diag["matched_expected_questions"]
        total_expected_questions += ques_diag["total_expected_questions"]
        gaps_addressed += ques_diag["gaps_addressed"]
        total_gaps += ques_diag["total_gaps"]

        if case["case_exact_match"]:
            case_exact_matches += 1

    confirmed_m = compute_prf(**counts["confirmed"])
    unclear_m = compute_prf(**counts["unclear"])
    missing_m = compute_prf(**counts["missing"])
    macro_f1 = compute_macro_f1([confirmed_m, unclear_m, missing_m])

    quote_validity = compute_quote_grounding_validity(valid_quotes, total_predicted_confirmed)
    false_conf_rate = compute_false_confirmation_rate(false_confirmations, total_predicted_confirmed)
    question_metrics = compute_question_relevance(
        relevant_questions=relevant_questions,
        total_predicted_questions=total_predicted_questions,
        matched_expected_questions=matched_expected_questions,
        total_expected_questions=total_expected_questions,
    )
    gap_coverage = safe_divide(gaps_addressed, total_gaps)
    question_metrics["gaps_addressed"] = gaps_addressed
    question_metrics["total_gaps"] = total_gaps
    question_metrics["gap_coverage_rate"] = round(gap_coverage, 4) if gap_coverage is not None else None

    case_exact_rate = safe_divide(case_exact_matches, len(case_results))

    return {
        "num_cases": len(case_results),
        "per_class": {
            "confirmed": confirmed_m.to_dict(),
            "unclear": unclear_m.to_dict(),
            "missing": missing_m.to_dict(),
        },
        "macro_f1": macro_f1,
        "quote_grounding": {
            "quote_grounding_validity": quote_validity,
            "valid_quotes": valid_quotes,
            "ungrounded_quotes": ungrounded_quotes,
            "total_predicted_confirmed": total_predicted_confirmed,
        },
        "false_confirmations": {
            "false_confirmation_rate": false_conf_rate,
            "total_false_confirmations": false_confirmations,
            "ungrounded_only_count": ungrounded_only_count,
            "unsupported_claim_count": unsupported_claim_count,
            "ungrounded_and_unsupported_count": ungrounded_and_unsupported_count,
            "total_predicted_confirmed": total_predicted_confirmed,
        },
        "missing_information_detection": missing_m.to_dict(),
        "question_evaluation": question_metrics,
        "case_exact_match": {
            "case_exact_match_rate": round(case_exact_rate, 4) if case_exact_rate is not None else None,
            "exact_match_count": case_exact_matches,
            "num_cases": len(case_results),
        },
    }


def aggregate_evaluation_metrics(case_results: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate overall, by-category, and by-difficulty evaluation metrics."""
    if not case_results:
        raise ValueError("Cannot aggregate metrics from an empty list of case results.")

    overall = _aggregate_subset(case_results)

    by_category_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_difficulty_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for case in case_results:
        by_category_groups[case["category"]].append(case)
        by_difficulty_groups[case["difficulty"]].append(case)

    by_category = {
        cat: _aggregate_subset(group)
        for cat, group in sorted(by_category_groups.items())
    }
    by_difficulty = {
        diff: _aggregate_subset(group)
        for diff, group in sorted(by_difficulty_groups.items())
    }

    return {
        "overall": overall,
        "by_category": by_category,
        "by_difficulty": by_difficulty,
    }
