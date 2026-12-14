# BriefReady – Data & Evaluation Workspace

Independent data, benchmarking, and evaluation harness for the **BriefReady** project. This workspace operates completely separately from the main BriefReady web application (frontend, backend, database, and AI engine).

## 1. Project Purpose

BriefReady converts vague, informal client requests into structured project briefs with one strict rule: **never present assumptions as confirmed facts**. This workspace provides:

- The canonical 100-case labelled evaluation workbook (`BriefReady_100_Evaluation_Cases.xlsx`).
- Deterministic, stratified `dev` / `validation` / `test` splits (`70 / 15 / 15`, `seed=42`).
- Automated evaluation scripts to score BriefReady AI JSON predictions against ground truth across **Confirmed**, **Unclear**, **Missing**, **Quote Grounding**, **False Confirmations**, and **Follow-up Question Relevance**.
- Unit tests and sample prediction fixtures to verify the evaluation pipeline.

## 2. Folder Structure

```text
BriefReady_Data_Evaluation/
│
├── dataset/
│   ├── BriefReady_100_Evaluation_Cases.xlsx   # Unmodified 100-case benchmark workbook
│   └── splits.json                            # Reproducible 70/15/15 split manifest (seed=42)
│
├── evaluation/
│   ├── __init__.py
│   ├── compare_outputs.py                     # Loaders, validators, matching, quote/gap checks
│   ├── evaluate.py                            # CLI runner and JSON/Markdown report generator
│   └── metrics.py                             # Precision, Recall, F1, Macro F1, safety metrics
│
├── results/                                   # Generated JSON and Markdown evaluation reports
│
├── documentation/
│   ├── annotation_guide.md                    # Label definitions, schema, and dataset notes
│   └── evaluation_methodology.md              # Matching rules, formulas, and split protocol
│
├── sample_data/                               # Synthetic sample predictions for pipeline testing
├── tests/                                     # Unit tests for metrics, validation, and CLI
├── requirements.txt
└── README.md
```

## 3. Required Python Dependencies

- **Python:** 3.10+ (tested on Python 3.13.5)
- **Packages:** `openpyxl>=3.1.0` (listed in `requirements.txt`)

Install dependencies:

```bash
pip install -r requirements.txt
```

## 4. How to Run the Evaluation

Run all commands from inside `BriefReady_Data_Evaluation/`.

### Inspect the dataset and verify gold quote integrity

```bash
python evaluation/evaluate.py --inspect-dataset
```

### Regenerate the reproducible dataset split (already saved in `dataset/splits.json`)

```bash
python evaluation/evaluate.py --create-splits --seed 42
```

### Evaluate AI predictions on a specific split

During development and iteration, evaluate on `dev` or `validation`:

```bash
python evaluation/evaluate.py --predictions path/to/predictions.json --split validation
```

For final held-out reporting only (do not tune on `test`):

```bash
python evaluation/evaluate.py --predictions path/to/predictions.json --split test
```

### Optional CLI flags

- `--split all|dev|validation|test` (default: `all`)
- `--output results/custom_report.json`
- `--markdown-report results/custom_report.md`
- `--similarity-threshold 0.50` (item matching threshold)
- `--question-threshold 0.40` (expected-question matching threshold)
- `--strict-exact` (require normalized exact string matching instead of token/similarity matching)
- `--allow-missing-cases` (evaluate a partial prediction subset without raising an error for omitted cases)

### Run the unit test suite

```bash
python -m unittest discover -s tests -v
```

## 5. Expected Input Format for Predictions

Predictions exported from the BriefReady AI module should be saved as UTF-8 JSON using one of three accepted top-level shapes:

1. A JSON array of case objects (recommended):

```json
[
  {
    "case_id": "BR001",
    "confirmed": [
      {
        "requirement": "Create a 4-page dental clinic website",
        "quote": "Build a 4-page website for our dental clinic"
      }
    ],
    "unclear": [
      {
        "phrase": "welcoming",
        "reason": "Subjective design tone; needs visual references or tone examples."
      }
    ],
    "missing": [
      "budget",
      "hosting",
      "clinic address and contact details",
      "content and images",
      "revision allowance"
    ],
    "questions": [
      "What budget and hosting arrangement should we use?",
      "Can you provide approved clinic copy, images, address and contact details?"
    ]
  }
]
```

2. A wrapper object `{"predictions": [ ... ]}`.
3. A dictionary keyed by `case_id`: `{"BR001": { "confirmed": [...], ... }}`.

## 6. How to Interpret the Evaluation Report

Each evaluation run generates both a machine-readable JSON file (`results/evaluation_report_<split>.json`) and a readable summary (`results/evaluation_report_<split>.md`):

- **Per-Class Precision / Recall / F1 (`confirmed`, `unclear`, `missing`):**
  - High **Confirmed Precision** with low **False-Confirmation Rate** means the system is not hallucinating or promoting assumptions into confirmed facts.
  - **Unclear F1** tracks whether subjective/ambiguous phrases (such as *"welcoming"*, *"modern"*, *"convert well"*) are flagged instead of silently resolved.
  - **Missing F1** measures how accurately critical template gaps (`budget`, `deadline`, `hosting`, etc.) are detected.
- **Macro F1:** Unweighted average across all three classes (`confirmed`, `unclear`, `missing`), ensuring rare `unclear` errors remain visible.
- **Quote-Grounding Validity:** Target is **100%** (`1.0000`). Any value below 100% indicates Confirmed items with missing, altered, or fabricated quotes.
- **False-Confirmation Rate:** Target is **0%** (`0.0000`). Section 5 of the Markdown report lists every flagged false confirmation with its failure type (`ungrounded_quote`, `unsupported_claim`, or `ungrounded_and_unsupported`).
- **Question Evaluation:** `question_relevance_rate` shows what share of generated questions map to real gaps or expected questions; `gap_coverage_rate` shows how much of the case's open gaps the questions address.
- **Breakdowns (`by_difficulty`, `by_category`):** Pinpoint whether errors concentrate on `hard` requests or specific domains (e.g., `ecommerce`, `data_dashboard`).
