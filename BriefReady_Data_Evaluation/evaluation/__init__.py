"""BriefReady Data & Evaluation package."""

from .compare_outputs import (
    CaseEvaluation,
    DatasetCase,
    PredictionValidationError,
    compare_case,
    evaluate_cases,
    generate_splits,
    is_quote_grounded,
    load_dataset,
    load_predictions,
    load_splits,
    save_splits,
)
from .metrics import (
    ClassMetrics,
    aggregate_evaluation_metrics,
    compute_false_confirmation_rate,
    compute_macro_f1,
    compute_prf,
    compute_question_relevance,
    compute_quote_grounding_validity,
)

__all__ = [
    "CaseEvaluation",
    "ClassMetrics",
    "DatasetCase",
    "PredictionValidationError",
    "aggregate_evaluation_metrics",
    "compare_case",
    "compute_false_confirmation_rate",
    "compute_macro_f1",
    "compute_prf",
    "compute_question_relevance",
    "compute_quote_grounding_validity",
    "evaluate_cases",
    "generate_splits",
    "is_quote_grounded",
    "load_dataset",
    "load_predictions",
    "load_splits",
    "save_splits",
]
