"""Dataset loading, prediction validation, output comparison, and splitting.

Compares BriefReady AI predictions against the labelled Excel ground truth
across Confirmed, Unclear, Missing, Quote Grounding, False Confirmations,
and Follow-up Question relevance.
"""

from __future__ import annotations

import json
import random
import re
from collections import defaultdict
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import openpyxl

from .metrics import compute_prf

REQUIRED_EXCEL_SHEET = "100 Test Cases"
REQUIRED_EXCEL_COLUMNS = [
    "case_id",
    "category",
    "difficulty",
    "client_message",
    "expected_confirmed_json",
    "expected_unclear_json",
    "expected_missing_json",
    "expected_questions_json",
]

_STOPWORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "for",
    "of",
    "to",
    "in",
    "on",
    "at",
    "by",
    "from",
    "with",
    "is",
    "are",
    "be",
    "will",
    "should",
    "can",
    "could",
    "would",
    "must",
    "do",
    "does",
    "our",
    "their",
    "your",
    "its",
    "it",
    "this",
    "that",
    "these",
    "those",
    "as",
    "into",
    "per",
    "each",
    "all",
    "we",
    "need",
    "which",
    "what",
    "who",
    "where",
    "when",
    "how",
    "there",
    "any",
}

_SYNONYM_MAP = {
    "website": "site",
    "webpage": "page",
    "application": "app",
    "ecommerce": "store",
    "e-commerce": "store",
    "shop": "store",
    "colour": "color",
    "colours": "colors",
    "organise": "organize",
    "organised": "organized",
    "cancelled": "canceled",
    "customised": "customized",
    "signup": "signups",
    "sign-up": "signups",
    "faqs": "faq",
    "photos": "images",
    "photographs": "images",
    "pictures": "images",
    "timeline": "deadline",
    "due": "deadline",
    "launch": "deadline",
    "cost": "budget",
    "pricing": "price",
    "prices": "price",
    "build": "create",
    "make": "create",
    "develop": "create",
    "design": "create",
    "set": "create",
    "include": "has",
    "provide": "supply",
    "supplies": "supply",
    "supplied": "supply",
    "existing": "current",
    "enquiry": "inquiry",
    "enquiries": "inquiries",
    "catalogue": "catalog",
    "recognise": "recognize",
    "authorisation": "authorization",
    "authorization": "auth",
    "authentication": "auth",
}


class DatasetValidationError(ValueError):
    """Raised when the evaluation Excel dataset is missing or malformed."""


class PredictionValidationError(ValueError):
    """Raised when the predictions JSON file violates expected schema rules."""


@dataclass(frozen=True)
class DatasetCase:
    """Single ground-truth evaluation case loaded from the Excel workbook."""

    case_id: str
    category: str
    difficulty: str
    client_message: str
    expected_confirmed: list[dict[str, str]]
    expected_unclear: list[dict[str, str]]
    expected_missing: list[str]
    expected_questions: list[str]


@dataclass
class CaseEvaluation:
    """Full comparison result for a single case."""

    case_id: str
    category: str
    difficulty: str
    confirmed: dict[str, Any]
    unclear: dict[str, Any]
    missing: dict[str, Any]
    quote_grounding: dict[str, Any]
    false_confirmations: dict[str, Any]
    questions: dict[str, Any]
    case_exact_match: bool
    details: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Convert case evaluation into a serializable dictionary."""
        return asdict(self)


def normalize_text(text: str) -> str:
    """Normalize text for comparison while preserving numbers and meaning."""
    cleaned = text.lower().strip()
    cleaned = cleaned.replace("e-commerce", "ecommerce").replace("sign-up", "signup")
    cleaned = re.sub(r"(\d),(\d)", r"\1\2", cleaned)
    cleaned = re.sub(r"[^\w\s$%]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def tokenize(text: str) -> set[str]:
    """Extract normalized content tokens with light synonym canonicalization."""
    norm = normalize_text(text)
    tokens: set[str] = set()
    for raw_tok in norm.split():
        if raw_tok in _STOPWORDS:
            continue
        tok = _SYNONYM_MAP.get(raw_tok, raw_tok)
        if len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss"):
            tok = tok[:-1]
        tokens.add(tok)
    return tokens


def text_similarity(a: str, b: str) -> float:
    """Compute similarity in [0.0, 1.0] combining exact, containment, token F1, and char ratio."""
    norm_a = normalize_text(a)
    norm_b = normalize_text(b)
    if not norm_a or not norm_b:
        return 0.0
    if norm_a == norm_b:
        return 1.0

    toks_a = tokenize(a)
    toks_b = tokenize(b)

    if (len(norm_a) >= 5 and norm_a in norm_b) or (len(norm_b) >= 5 and norm_b in norm_a):
        if toks_a and toks_b:
            overlap = len(toks_a & toks_b)
            dice = (2.0 * overlap) / (len(toks_a) + len(toks_b))
            return max(0.85, dice)
        return 0.85

    if toks_a and toks_b:
        overlap = len(toks_a & toks_b)
        token_f1 = (2.0 * overlap) / (len(toks_a) + len(toks_b))
    else:
        token_f1 = 0.0

    char_ratio = SequenceMatcher(None, norm_a, norm_b).ratio()
    return round(0.65 * token_f1 + 0.35 * char_ratio, 4)


def is_quote_grounded(quote: str, client_message: str) -> dict[str, Any]:
    """Validate whether a supporting quote is an exact substring of client_message."""
    if not isinstance(quote, str) or not quote.strip():
        return {
            "exact_match": False,
            "whitespace_normalized_match": False,
            "reason": "empty_or_missing_quote",
        }
    exact = quote in client_message
    ws_norm_quote = re.sub(r"\s+", " ", quote).strip()
    ws_norm_msg = re.sub(r"\s+", " ", client_message).strip()
    ws_match = bool(ws_norm_quote) and (ws_norm_quote in ws_norm_msg)
    return {
        "exact_match": exact,
        "whitespace_normalized_match": ws_match,
        "reason": "valid_exact_substring" if exact else (
            "whitespace_mismatch_only" if ws_match else "not_found_in_client_message"
        ),
    }


def _parse_json_cell(raw_value: Any, case_id: str, col_name: str) -> list[Any]:
    """Parse and validate a JSON list cell from the Excel dataset."""
    if not isinstance(raw_value, str):
        raise DatasetValidationError(
            f"Case {case_id}: column '{col_name}' must contain a JSON string, got {type(raw_value).__name__}."
        )
    try:
        parsed = json.loads(raw_value)
    except json.JSONDecodeError as exc:
        raise DatasetValidationError(
            f"Case {case_id}: invalid JSON in column '{col_name}': {exc}"
        ) from exc
    if not isinstance(parsed, list):
        raise DatasetValidationError(
            f"Case {case_id}: column '{col_name}' must decode to a JSON list."
        )
    return parsed


def load_dataset(xlsx_path: str | Path) -> list[DatasetCase]:
    """Load and validate all cases from the BriefReady Excel dataset."""
    path = Path(xlsx_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    wb = openpyxl.load_workbook(path, data_only=True)
    if REQUIRED_EXCEL_SHEET not in wb.sheetnames:
        raise DatasetValidationError(
            f"Missing required sheet '{REQUIRED_EXCEL_SHEET}' in {path}. Found: {wb.sheetnames}"
        )

    ws = wb[REQUIRED_EXCEL_SHEET]
    headers = [ws.cell(1, col).value for col in range(1, ws.max_column + 1)]
    missing_cols = [col for col in REQUIRED_EXCEL_COLUMNS if col not in headers]
    if missing_cols:
        raise DatasetValidationError(
            f"Missing required columns in '{REQUIRED_EXCEL_SHEET}': {missing_cols}"
        )
    col_idx = {name: headers.index(name) + 1 for name in REQUIRED_EXCEL_COLUMNS}

    cases: list[DatasetCase] = []
    seen_ids: set[str] = set()
    for row in range(2, ws.max_row + 1):
        case_id = ws.cell(row, col_idx["case_id"]).value
        if case_id is None:
            continue
        case_id = str(case_id).strip()
        if case_id in seen_ids:
            raise DatasetValidationError(f"Duplicate case_id '{case_id}' found at row {row}.")
        seen_ids.add(case_id)

        category = str(ws.cell(row, col_idx["category"]).value or "").strip()
        difficulty = str(ws.cell(row, col_idx["difficulty"]).value or "").strip()
        client_message = str(ws.cell(row, col_idx["client_message"]).value or "")
        if not client_message.strip():
            raise DatasetValidationError(f"Case {case_id}: client_message is empty.")

        expected_confirmed = _parse_json_cell(
            ws.cell(row, col_idx["expected_confirmed_json"]).value,
            case_id,
            "expected_confirmed_json",
        )
        for item in expected_confirmed:
            if not isinstance(item, dict) or "requirement" not in item or "quote" not in item:
                raise DatasetValidationError(
                    f"Case {case_id}: expected_confirmed_json entries must have 'requirement' and 'quote'."
                )

        expected_unclear = _parse_json_cell(
            ws.cell(row, col_idx["expected_unclear_json"]).value,
            case_id,
            "expected_unclear_json",
        )
        for item in expected_unclear:
            if not isinstance(item, dict) or "phrase" not in item or "reason" not in item:
                raise DatasetValidationError(
                    f"Case {case_id}: expected_unclear_json entries must have 'phrase' and 'reason'."
                )

        expected_missing = _parse_json_cell(
            ws.cell(row, col_idx["expected_missing_json"]).value,
            case_id,
            "expected_missing_json",
        )
        expected_questions = _parse_json_cell(
            ws.cell(row, col_idx["expected_questions_json"]).value,
            case_id,
            "expected_questions_json",
        )

        cases.append(
            DatasetCase(
                case_id=case_id,
                category=category,
                difficulty=difficulty,
                client_message=client_message,
                expected_confirmed=[
                    {"requirement": str(x["requirement"]), "quote": str(x["quote"])}
                    for x in expected_confirmed
                ],
                expected_unclear=[
                    {"phrase": str(x["phrase"]), "reason": str(x["reason"])}
                    for x in expected_unclear
                ],
                expected_missing=[str(x) for x in expected_missing],
                expected_questions=[str(x) for x in expected_questions],
            )
        )

    return cases


def _normalize_prediction_record(raw_case: dict[str, Any], case_id: str) -> dict[str, Any]:
    """Validate and normalize one case prediction record."""
    if not isinstance(raw_case, dict):
        raise PredictionValidationError(f"Prediction for '{case_id}' must be a JSON object.")

    normalized: dict[str, Any] = {"case_id": case_id}

    # confirmed: list of {"requirement": str, "quote": str}
    raw_confirmed = raw_case.get("confirmed", [])
    if not isinstance(raw_confirmed, list):
        raise PredictionValidationError(f"Case '{case_id}': 'confirmed' must be a list.")
    confirmed_items: list[dict[str, str]] = []
    for idx, item in enumerate(raw_confirmed):
        if isinstance(item, dict):
            req = item.get("requirement", item.get("text", ""))
            quote = item.get("quote", "")
            if not isinstance(req, str):
                raise PredictionValidationError(
                    f"Case '{case_id}': confirmed[{idx}].requirement must be a string."
                )
            if quote is None:
                quote = ""
            if not isinstance(quote, str):
                raise PredictionValidationError(
                    f"Case '{case_id}': confirmed[{idx}].quote must be a string."
                )
            confirmed_items.append({"requirement": req.strip(), "quote": quote})
        elif isinstance(item, str):
            # Tolerate plain string entries while flagging missing quote during grounding check
            confirmed_items.append({"requirement": item.strip(), "quote": ""})
        else:
            raise PredictionValidationError(
                f"Case '{case_id}': confirmed[{idx}] must be an object with 'requirement' and 'quote'."
            )
    normalized["confirmed"] = confirmed_items

    # unclear: list of {"phrase": str, "reason": str}
    raw_unclear = raw_case.get("unclear", [])
    if not isinstance(raw_unclear, list):
        raise PredictionValidationError(f"Case '{case_id}': 'unclear' must be a list.")
    unclear_items: list[dict[str, str]] = []
    for idx, item in enumerate(raw_unclear):
        if isinstance(item, dict):
            phrase = item.get("phrase", item.get("text", ""))
            reason = item.get("reason", "")
            if not isinstance(phrase, str) or not isinstance(reason, str):
                raise PredictionValidationError(
                    f"Case '{case_id}': unclear[{idx}] 'phrase' and 'reason' must be strings."
                )
            unclear_items.append({"phrase": phrase.strip(), "reason": reason.strip()})
        elif isinstance(item, str):
            unclear_items.append({"phrase": item.strip(), "reason": ""})
        else:
            raise PredictionValidationError(
                f"Case '{case_id}': unclear[{idx}] must be an object or string."
            )
    normalized["unclear"] = unclear_items

    # missing: list[str]
    raw_missing = raw_case.get("missing", [])
    if not isinstance(raw_missing, list):
        raise PredictionValidationError(f"Case '{case_id}': 'missing' must be a list.")
    missing_items: list[str] = []
    for idx, item in enumerate(raw_missing):
        if isinstance(item, str):
            missing_items.append(item.strip())
        elif isinstance(item, dict) and isinstance(item.get("field"), str):
            missing_items.append(item["field"].strip())
        else:
            raise PredictionValidationError(
                f"Case '{case_id}': missing[{idx}] must be a string."
            )
    normalized["missing"] = missing_items

    # questions: list[str]
    raw_questions = raw_case.get("questions", raw_case.get("follow_up_questions", []))
    if not isinstance(raw_questions, list):
        raise PredictionValidationError(f"Case '{case_id}': 'questions' must be a list.")
    questions_items: list[str] = []
    for idx, item in enumerate(raw_questions):
        if isinstance(item, str):
            questions_items.append(item.strip())
        elif isinstance(item, dict) and isinstance(item.get("question"), str):
            questions_items.append(item["question"].strip())
        else:
            raise PredictionValidationError(
                f"Case '{case_id}': questions[{idx}] must be a string."
            )
    normalized["questions"] = questions_items

    return normalized


def load_predictions(json_path: str | Path) -> dict[str, dict[str, Any]]:
    """Load and validate BriefReady AI predictions from a JSON file.

    Supported top-level JSON formats:
    1. List of objects, each with 'case_id', 'confirmed', 'unclear', 'missing', 'questions'.
    2. Object with a 'predictions' list under that key.
    3. Mapping from case_id -> prediction object.
    """
    path = Path(json_path)
    if not path.exists():
        raise FileNotFoundError(f"Predictions file not found: {path}")

    try:
        raw_data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PredictionValidationError(f"Invalid JSON in predictions file {path}: {exc}") from exc

    records: list[tuple[str, dict[str, Any]]] = []
    if isinstance(raw_data, list):
        for idx, entry in enumerate(raw_data):
            if not isinstance(entry, dict) or not entry.get("case_id"):
                raise PredictionValidationError(
                    f"Prediction entry at index {idx} must be an object containing 'case_id'."
                )
            records.append((str(entry["case_id"]).strip(), entry))
    elif isinstance(raw_data, dict):
        if "predictions" in raw_data and isinstance(raw_data["predictions"], list):
            for idx, entry in enumerate(raw_data["predictions"]):
                if not isinstance(entry, dict) or not entry.get("case_id"):
                    raise PredictionValidationError(
                        f"Prediction entry at predictions[{idx}] must contain 'case_id'."
                    )
                records.append((str(entry["case_id"]).strip(), entry))
        else:
            for key, entry in raw_data.items():
                if not isinstance(entry, dict):
                    raise PredictionValidationError(
                        f"Prediction value for '{key}' must be an object."
                    )
                cid = str(entry.get("case_id", key)).strip()
                records.append((cid, entry))
    else:
        raise PredictionValidationError(
            "Predictions JSON must be a list of case objects, a {'predictions': [...]} object, or a {case_id: {...}} mapping."
        )

    by_id: dict[str, dict[str, Any]] = {}
    for cid, entry in records:
        if cid in by_id:
            raise PredictionValidationError(f"Duplicate prediction for case_id '{cid}'.")
        by_id[cid] = _normalize_prediction_record(entry, cid)
    return by_id


def _greedy_bipartite_match(
    preds: list[str],
    golds: list[str],
    threshold: float,
    strict_exact: bool = False,
) -> tuple[list[tuple[int, int, float]], list[int], list[int]]:
    """Find a 1-to-1 greedy optimal matching between predicted and expected strings."""
    candidates: list[tuple[float, int, int]] = []
    for p_idx, p_str in enumerate(preds):
        for g_idx, g_str in enumerate(golds):
            if strict_exact:
                score = 1.0 if normalize_text(p_str) == normalize_text(g_str) else 0.0
            else:
                score = text_similarity(p_str, g_str)
            if score >= threshold:
                candidates.append((score, p_idx, g_idx))

    candidates.sort(key=lambda item: item[0], reverse=True)
    matched_preds: set[int] = set()
    matched_golds: set[int] = set()
    matches: list[tuple[int, int, float]] = []

    for score, p_idx, g_idx in candidates:
        if p_idx not in matched_preds and g_idx not in matched_golds:
            matched_preds.add(p_idx)
            matched_golds.add(g_idx)
            matches.append((p_idx, g_idx, score))

    unmatched_preds = [i for i in range(len(preds)) if i not in matched_preds]
    unmatched_golds = [j for j in range(len(golds)) if j not in matched_golds]
    return matches, unmatched_preds, unmatched_golds


def _question_addresses_gap(question: str, gaps: list[str]) -> tuple[bool, list[str]]:
    """Check whether a follow-up question addresses at least one actual unclear/missing gap."""
    q_tokens = tokenize(question)
    q_norm = normalize_text(question)
    matched_gaps: list[str] = []
    for gap in gaps:
        g_norm = normalize_text(gap)
        g_tokens = tokenize(gap)
        if not g_norm:
            continue
        if (len(g_norm) >= 4 and g_norm in q_norm) or (q_tokens & g_tokens):
            matched_gaps.append(gap)
        elif text_similarity(question, gap) >= 0.45:
            matched_gaps.append(gap)
    return bool(matched_gaps), matched_gaps


def compare_case(
    case: DatasetCase,
    prediction: dict[str, Any],
    similarity_threshold: float = 0.50,
    question_threshold: float = 0.40,
    strict_exact: bool = False,
) -> CaseEvaluation:
    """Compare one predicted case output against its expected Excel annotations."""
    effective_threshold = 1.0 if strict_exact else similarity_threshold
    effective_q_threshold = 1.0 if strict_exact else question_threshold

    # 1. Confirmed evaluation + Quote grounding + False confirmations
    pred_confirmed = prediction.get("confirmed", [])
    gold_confirmed = case.expected_confirmed

    quote_checks = [
        is_quote_grounded(item.get("quote", ""), case.client_message)
        for item in pred_confirmed
    ]
    valid_quotes = sum(1 for qc in quote_checks if qc["exact_match"])
    ungrounded_quotes = len(pred_confirmed) - valid_quotes

    # First match requirements text 1-to-1 against expected confirmed requirements
    pred_req_texts = [item["requirement"] for item in pred_confirmed]
    gold_req_texts = [item["requirement"] for item in gold_confirmed]
    conf_matches_raw, _, _ = _greedy_bipartite_match(
        pred_req_texts,
        gold_req_texts,
        threshold=effective_threshold,
        strict_exact=strict_exact,
    )
    matched_pred_to_gold = {p_idx: (g_idx, score) for p_idx, g_idx, score in conf_matches_raw}

    # Enforce BriefReady rule: Confirmed TP requires BOTH semantic match AND exact quote grounding.
    conf_tp = 0
    matched_gold_indices: set[int] = set()
    false_confirmation_items: list[dict[str, Any]] = []
    ungrounded_only_count = 0
    unsupported_claim_count = 0
    ungrounded_and_unsupported_count = 0

    for p_idx, pred_item in enumerate(pred_confirmed):
        quote_ok = quote_checks[p_idx]["exact_match"]
        sem_match = p_idx in matched_pred_to_gold
        if quote_ok and sem_match:
            g_idx, _ = matched_pred_to_gold[p_idx]
            conf_tp += 1
            matched_gold_indices.add(g_idx)
        else:
            if not quote_ok and not sem_match:
                fc_type = "ungrounded_and_unsupported"
                ungrounded_and_unsupported_count += 1
            elif not quote_ok:
                fc_type = "ungrounded_quote"
                ungrounded_only_count += 1
            else:
                fc_type = "unsupported_claim"
                unsupported_claim_count += 1
            false_confirmation_items.append(
                {
                    "requirement": pred_item["requirement"],
                    "quote": pred_item["quote"],
                    "failure_type": fc_type,
                    "quote_check": quote_checks[p_idx],
                }
            )

    conf_fp = len(pred_confirmed) - conf_tp
    conf_fn = len(gold_confirmed) - len(matched_gold_indices)
    conf_metrics = compute_prf(conf_tp, conf_fp, conf_fn).to_dict()

    # 2. Unclear evaluation (matched primarily on phrase)
    pred_unclear = prediction.get("unclear", [])
    gold_unclear = case.expected_unclear
    pred_unclear_phrases = [item["phrase"] for item in pred_unclear]
    gold_unclear_phrases = [item["phrase"] for item in gold_unclear]
    uncl_matches, uncl_fp_idx, uncl_fn_idx = _greedy_bipartite_match(
        pred_unclear_phrases,
        gold_unclear_phrases,
        threshold=effective_threshold,
        strict_exact=strict_exact,
    )
    uncl_metrics = compute_prf(len(uncl_matches), len(uncl_fp_idx), len(uncl_fn_idx)).to_dict()

    # 3. Missing information evaluation
    pred_missing = prediction.get("missing", [])
    gold_missing = case.expected_missing
    miss_matches, miss_fp_idx, miss_fn_idx = _greedy_bipartite_match(
        pred_missing,
        gold_missing,
        threshold=effective_threshold,
        strict_exact=strict_exact,
    )
    miss_metrics = compute_prf(len(miss_matches), len(miss_fp_idx), len(miss_fn_idx)).to_dict()

    # 4. Follow-up question relevance evaluation
    pred_questions = prediction.get("questions", [])
    gold_questions = case.expected_questions
    q_matches, _, _ = _greedy_bipartite_match(
        pred_questions,
        gold_questions,
        threshold=effective_q_threshold,
        strict_exact=strict_exact,
    )
    matched_q_pred_indices = {p_idx for p_idx, _, _ in q_matches}
    all_gaps = list(gold_missing) + [item["phrase"] for item in gold_unclear]

    relevant_question_count = 0
    covered_gaps: set[str] = set()
    question_details: list[dict[str, Any]] = []
    for q_idx, q_text in enumerate(pred_questions):
        matches_expected_q = q_idx in matched_q_pred_indices
        addresses_gap, matched_gaps = _question_addresses_gap(q_text, all_gaps)
        is_relevant = matches_expected_q or addresses_gap
        if is_relevant:
            relevant_question_count += 1
        covered_gaps.update(matched_gaps)
        question_details.append(
            {
                "question": q_text,
                "is_relevant": is_relevant,
                "matches_expected_question": matches_expected_q,
                "addressed_gaps": matched_gaps,
            }
        )

    case_exact = (
        conf_fp == 0
        and conf_fn == 0
        and len(uncl_fp_idx) == 0
        and len(uncl_fn_idx) == 0
        and len(miss_fp_idx) == 0
        and len(miss_fn_idx) == 0
        and ungrounded_quotes == 0
    )

    return CaseEvaluation(
        case_id=case.case_id,
        category=case.category,
        difficulty=case.difficulty,
        confirmed=conf_metrics,
        unclear=uncl_metrics,
        missing=miss_metrics,
        quote_grounding={
            "valid_quotes": valid_quotes,
            "ungrounded_quotes": ungrounded_quotes,
            "total_predicted_confirmed": len(pred_confirmed),
        },
        false_confirmations={
            "total_false_confirmations": len(false_confirmation_items),
            "ungrounded_only_count": ungrounded_only_count,
            "unsupported_claim_count": unsupported_claim_count,
            "ungrounded_and_unsupported_count": ungrounded_and_unsupported_count,
        },
        questions={
            "relevant_questions": relevant_question_count,
            "total_predicted_questions": len(pred_questions),
            "matched_expected_questions": len(q_matches),
            "total_expected_questions": len(gold_questions),
            "gaps_addressed": len(covered_gaps),
            "total_gaps": len(all_gaps),
        },
        case_exact_match=case_exact,
        details={
            "false_confirmation_items": false_confirmation_items,
            "unmatched_predicted_unclear": [pred_unclear[i] for i in uncl_fp_idx],
            "missed_expected_unclear": [gold_unclear[i] for i in uncl_fn_idx],
            "unmatched_predicted_missing": [pred_missing[i] for i in miss_fp_idx],
            "missed_expected_missing": [gold_missing[i] for i in miss_fn_idx],
            "question_assessments": question_details,
        },
    )


def evaluate_cases(
    cases: list[DatasetCase],
    predictions_by_id: dict[str, dict[str, Any]],
    similarity_threshold: float = 0.50,
    question_threshold: float = 0.40,
    strict_exact: bool = False,
    allow_missing_cases: bool = False,
) -> list[dict[str, Any]]:
    """Evaluate a list of dataset cases against prediction records."""
    missing_ids = [c.case_id for c in cases if c.case_id not in predictions_by_id]
    if missing_ids and not allow_missing_cases:
        preview = ", ".join(missing_ids[:10])
        suffix = "..." if len(missing_ids) > 10 else ""
        raise PredictionValidationError(
            f"Predictions missing {len(missing_ids)} case(s) in selected split: {preview}{suffix}"
        )

    results: list[dict[str, Any]] = []
    for case in cases:
        if case.case_id not in predictions_by_id:
            continue
        eval_res = compare_case(
            case=case,
            prediction=predictions_by_id[case.case_id],
            similarity_threshold=similarity_threshold,
            question_threshold=question_threshold,
            strict_exact=strict_exact,
        )
        results.append(eval_res.to_dict())

    if not results:
        raise PredictionValidationError("No overlapping case_ids found between dataset and predictions.")
    return results


def generate_splits(
    cases: list[DatasetCase],
    seed: int = 42,
    dev_count: int = 70,
    val_count: int = 15,
    test_count: int = 15,
) -> dict[str, Any]:
    """Create a deterministic, category-stratified dev/validation/test split.

    Ensures cases containing 'unclear' items are represented in all three splits
    and guarantees exact split sizes summing to len(cases).
    """
    if dev_count + val_count + test_count != len(cases):
        raise ValueError(
            f"Split counts ({dev_count}+{val_count}+{test_count}) must equal total cases ({len(cases)})."
        )

    rng = random.Random(seed)
    unclear_cases = [c for c in cases if len(c.expected_unclear) > 0]
    other_cases = [c for c in cases if len(c.expected_unclear) == 0]

    # Allocate unclear cases across dev / validation / test (e.g., 5 / 1 / 1 for 7 cases)
    rng.shuffle(unclear_cases)
    val_unclear_n = max(1, round(len(unclear_cases) * (val_count / len(cases)))) if unclear_cases else 0
    test_unclear_n = max(1, round(len(unclear_cases) * (test_count / len(cases)))) if unclear_cases else 0
    dev_unclear_n = len(unclear_cases) - val_unclear_n - test_unclear_n

    split_buckets: dict[str, list[DatasetCase]] = {
        "dev": unclear_cases[:dev_unclear_n],
        "validation": unclear_cases[dev_unclear_n : dev_unclear_n + val_unclear_n],
        "test": unclear_cases[dev_unclear_n + val_unclear_n :],
    }

    # Group remaining cases by category and ensure every category is represented across splits
    by_cat: dict[str, list[DatasetCase]] = defaultdict(list)
    for c in other_cases:
        by_cat[c.category].append(c)

    cat_names = sorted(by_cat)
    for cat in cat_names:
        rng.shuffle(by_cat[cat])

    # Pass 1: Ensure every category has at least 1 case in validation and test (accounting for unclear cases already placed)
    val_cats = {c.category for c in split_buckets["validation"]}
    test_cats = {c.category for c in split_buckets["test"]}
    for cat in cat_names:
        if cat not in val_cats and len(split_buckets["validation"]) < val_count and by_cat[cat]:
            split_buckets["validation"].append(by_cat[cat].pop())
            val_cats.add(cat)
        if cat not in test_cats and len(split_buckets["test"]) < test_count and by_cat[cat]:
            split_buckets["test"].append(by_cat[cat].pop())
            test_cats.add(cat)

    # Pass 2: Round-robin across shuffled categories to fill remaining validation/test slots evenly
    shuffled_cats = list(cat_names)
    rng.shuffle(shuffled_cats)
    idx = 0
    while len(split_buckets["validation"]) < val_count:
        cat = shuffled_cats[idx % len(shuffled_cats)]
        if by_cat[cat]:
            split_buckets["validation"].append(by_cat[cat].pop())
        idx += 1
        if idx > 500:
            break

    rng.shuffle(shuffled_cats)
    idx = 0
    while len(split_buckets["test"]) < test_count:
        cat = shuffled_cats[idx % len(shuffled_cats)]
        if by_cat[cat]:
            split_buckets["test"].append(by_cat[cat].pop())
        idx += 1
        if idx > 500:
            break

    for cat in cat_names:
        split_buckets["dev"].extend(by_cat[cat])

    # Sort case_ids naturally within each split for readability
    splits_ids = {
        name: sorted(c.case_id for c in bucket)
        for name, bucket in split_buckets.items()
    }
    split_by_case_id: dict[str, str] = {}
    for split_name, ids in splits_ids.items():
        for cid in ids:
            split_by_case_id[cid] = split_name

    # Sanity verification
    assert len(splits_ids["dev"]) == dev_count
    assert len(splits_ids["validation"]) == val_count
    assert len(splits_ids["test"]) == test_count
    assert len(split_by_case_id) == len(cases)

    return {
        "random_seed": seed,
        "strategy": "category_and_unclear_stratified",
        "counts": {k: len(v) for k, v in splits_ids.items()},
        "splits": splits_ids,
        "split_by_case_id": split_by_case_id,
    }


def save_splits(splits_data: dict[str, Any], output_path: str | Path) -> None:
    """Write dataset split manifest to JSON."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(splits_data, indent=2) + "\n", encoding="utf-8")


def load_splits(splits_path: str | Path) -> dict[str, Any]:
    """Load dataset split manifest from JSON."""
    path = Path(splits_path)
    if not path.exists():
        raise FileNotFoundError(f"Splits manifest not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if "splits" not in data:
        raise ValueError(f"Invalid splits manifest at {path}: missing 'splits' key.")
    return data
