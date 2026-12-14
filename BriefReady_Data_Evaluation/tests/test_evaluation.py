"""Unit and integration tests for the BriefReady Data & Evaluation harness."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from evaluation.compare_outputs import (  # noqa: E402
    DatasetCase,
    PredictionValidationError,
    compare_case,
    generate_splits,
    is_quote_grounded,
    load_dataset,
    load_predictions,
    load_splits,
)
from evaluation.evaluate import main as evaluate_main  # noqa: E402
from evaluation.metrics import (  # noqa: E402
    compute_false_confirmation_rate,
    compute_macro_f1,
    compute_prf,
    compute_question_relevance,
    compute_quote_grounding_validity,
)

DATASET_PATH = WORKSPACE_ROOT / "dataset" / "BriefReady_100_Evaluation_Cases.xlsx"
SPLITS_PATH = WORKSPACE_ROOT / "dataset" / "splits.json"
SAMPLE_PREDICTIONS_PATH = WORKSPACE_ROOT / "sample_data" / "sample_predictions.json"


class TestDatasetAndSplits(unittest.TestCase):
    """Verify Excel loading, gold quote grounding, and deterministic splits."""

    def test_load_100_cases_and_gold_quotes(self) -> None:
        cases = load_dataset(DATASET_PATH)
        self.assertEqual(len(cases), 100)
        self.assertEqual(cases[0].case_id, "BR001")
        self.assertEqual(cases[-1].case_id, "BR100")

        for case in cases:
            for item in case.expected_confirmed:
                qc = is_quote_grounded(item["quote"], case.client_message)
                self.assertTrue(
                    qc["exact_match"],
                    f"Gold quote failed exact substring check in {case.case_id}: {item['quote']}",
                )

    def test_splits_are_disjoint_reproducible_and_stratified(self) -> None:
        cases = load_dataset(DATASET_PATH)
        split_a = generate_splits(cases, seed=42)
        split_b = generate_splits(cases, seed=42)
        self.assertEqual(split_a, split_b)

        dev_ids = set(split_a["splits"]["dev"])
        val_ids = set(split_a["splits"]["validation"])
        test_ids = set(split_a["splits"]["test"])
        self.assertEqual(len(dev_ids), 70)
        self.assertEqual(len(val_ids), 15)
        self.assertEqual(len(test_ids), 15)
        self.assertTrue(dev_ids.isdisjoint(val_ids))
        self.assertTrue(dev_ids.isdisjoint(test_ids))
        self.assertTrue(val_ids.isdisjoint(test_ids))

        saved_splits = load_splits(SPLITS_PATH)
        self.assertEqual(saved_splits["splits"], split_a["splits"])

        # All 9 categories and unclear cases appear in every split
        by_id = {c.case_id: c for c in cases}
        for split_name in ("dev", "validation", "test"):
            ids = split_a["splits"][split_name]
            cats = {by_id[cid].category for cid in ids}
            unclear_cases = [cid for cid in ids if by_id[cid].expected_unclear]
            self.assertEqual(len(cats), 9, f"{split_name} missing categories")
            self.assertGreaterEqual(len(unclear_cases), 1, f"{split_name} missing unclear case")


class TestMetrics(unittest.TestCase):
    """Verify metric calculations and zero-division edge cases."""

    def test_prf_and_macro_f1(self) -> None:
        m1 = compute_prf(tp=8, fp=2, fn=2)
        m2 = compute_prf(tp=1, fp=0, fn=1)
        m3 = compute_prf(tp=0, fp=0, fn=0)
        self.assertAlmostEqual(m1.precision, 0.8)
        self.assertAlmostEqual(m1.recall, 0.8)
        self.assertAlmostEqual(m1.f1, 0.8)
        self.assertAlmostEqual(m2.precision, 1.0)
        self.assertAlmostEqual(m2.recall, 0.5)
        self.assertAlmostEqual(m2.f1, 0.6667)
        self.assertEqual(m3.f1, 0.0)

        macro = compute_macro_f1([m1, m2, m3])
        self.assertAlmostEqual(macro, round((0.8 + 0.6667 + 0.0) / 3, 4))

    def test_grounding_and_false_confirmation_rates(self) -> None:
        self.assertEqual(compute_quote_grounding_validity(3, 4), 0.75)
        self.assertIsNone(compute_quote_grounding_validity(0, 0))
        self.assertEqual(compute_false_confirmation_rate(1, 4), 0.25)
        self.assertIsNone(compute_false_confirmation_rate(0, 0))

    def test_question_relevance_helper(self) -> None:
        q_res = compute_question_relevance(3, 4, 2, 4)
        self.assertEqual(q_res["question_relevance_rate"], 0.75)
        self.assertEqual(q_res["expected_question_recall"], 0.5)


class TestComparisonAndValidation(unittest.TestCase):
    """Verify quote grounding, false confirmation types, gap questions, and error handling."""

    def setUp(self) -> None:
        self.sample_case = DatasetCase(
            case_id="TEST01",
            category="web_design",
            difficulty="easy",
            client_message="Build a 4-page website for our clinic. Make it welcoming.",
            expected_confirmed=[
                {"requirement": "Build a 4-page website", "quote": "Build a 4-page website"},
                {"requirement": "For a clinic", "quote": "for our clinic"},
            ],
            expected_unclear=[{"phrase": "welcoming", "reason": "Subjective wording"}],
            expected_missing=["budget", "deadline"],
            expected_questions=["What is your budget and deadline?"],
        )

    def test_false_confirmations_and_question_relevance(self) -> None:
        prediction = {
            "case_id": "TEST01",
            "confirmed": [
                {"requirement": "Build a 4-page website", "quote": "Build a 4-page website"},
                {"requirement": "For a clinic", "quote": "for clinic"},  # ungrounded (missing 'our')
                {"requirement": "Budget is $1,000", "quote": "Build a 4-page website"},  # unsupported claim
                {"requirement": "Launch next week", "quote": "next week"},  # ungrounded + unsupported
            ],
            "unclear": [{"phrase": "welcoming", "reason": "Needs clarity"}],
            "missing": ["budget", "deadline"],
            "questions": [
                "What budget do you have?",
                "Do you prefer cats or dogs?",
            ],
        }
        result = compare_case(self.sample_case, prediction)
        self.assertEqual(result.confirmed["tp"], 1)
        self.assertEqual(result.confirmed["fp"], 3)
        self.assertEqual(result.confirmed["fn"], 1)
        self.assertEqual(result.quote_grounding["valid_quotes"], 2)
        self.assertEqual(result.quote_grounding["ungrounded_quotes"], 2)
        self.assertEqual(result.false_confirmations["total_false_confirmations"], 3)
        self.assertEqual(result.false_confirmations["ungrounded_only_count"], 1)
        self.assertEqual(result.false_confirmations["unsupported_claim_count"], 1)
        self.assertEqual(result.false_confirmations["ungrounded_and_unsupported_count"], 1)
        self.assertEqual(result.unclear["f1"], 1.0)
        self.assertEqual(result.missing["f1"], 1.0)
        self.assertEqual(result.questions["relevant_questions"], 1)
        self.assertEqual(result.questions["total_predicted_questions"], 2)
        self.assertFalse(result.case_exact_match)

    def test_invalid_prediction_json_raises_clear_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / "bad.json"
            bad_path.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(PredictionValidationError):
                load_predictions(bad_path)

            dup_path = Path(tmp) / "dup.json"
            dup_path.write_text(
                json.dumps([{"case_id": "BR001"}, {"case_id": "BR001"}]),
                encoding="utf-8",
            )
            with self.assertRaises(PredictionValidationError):
                load_predictions(dup_path)

    def test_cli_end_to_end_on_sample_validation_predictions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            json_out = Path(tmp) / "report.json"
            md_out = Path(tmp) / "report.md"
            exit_code = evaluate_main(
                [
                    "--dataset",
                    str(DATASET_PATH),
                    "--splits",
                    str(SPLITS_PATH),
                    "--predictions",
                    str(SAMPLE_PREDICTIONS_PATH),
                    "--split",
                    "validation",
                    "--output",
                    str(json_out),
                    "--markdown-report",
                    str(md_out),
                ]
            )
            self.assertEqual(exit_code, 0)
            self.assertTrue(json_out.exists())
            self.assertTrue(md_out.exists())
            report = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(report["summary"]["overall"]["num_cases"], 15)
            self.assertEqual(
                report["summary"]["overall"]["false_confirmations"]["total_false_confirmations"],
                3,
            )


if __name__ == "__main__":
    unittest.main()
