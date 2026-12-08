# BriefReady Evaluation Methodology

This document explains how [`evaluation/compare_outputs.py`](../evaluation/compare_outputs.py), [`evaluation/metrics.py`](../evaluation/metrics.py), and [`evaluation/evaluate.py`](../evaluation/evaluate.py) compare BriefReady AI predictions against [`BriefReady_100_Evaluation_Cases.xlsx`](../dataset/BriefReady_100_Evaluation_Cases.xlsx), and defines every metric formula.

## 1. Evaluation Workflow

1. **Load & validate dataset:** Read the `100 Test Cases` sheet from Excel, verify all 8 required columns, and parse all four JSON annotation columns.
2. **Filter by split:** Optionally restrict cases to `dev` (70), `validation` (15), or `test` (15) using [`splits.json`](../dataset/splits.json).
3. **Load & validate predictions:** Parse the AI output JSON file, check for duplicate `case_id`s, validate field types, and verify split coverage.
4. **Per-case comparison:** Match predicted vs. expected items 1-to-1 using optimal greedy bipartite matching, verify exact quote grounding, detect false confirmations, and evaluate follow-up question relevance.
5. **Aggregation:** Compute overall, per-difficulty, and per-category metrics and export JSON + Markdown reports into `results/`.

## 2. Item Matching Rules

Because free-text requirements, missing-field names, and questions may use minor phrasing variations (e.g., `"Build a website"` vs. `"Create a website"`), matching supports two modes:

- **Default semantic/token mode:**
  - Normalizes case, punctuation, and comma-formatted numbers (`1,200` → `1200`), removes light function stopwords, applies light canonical synonyms (e.g., `website`/`site`, `colour`/`color`, `photos`/`images`), and computes a score in `[0.0, 1.0]`:
    $$\text{similarity}(a, b) = 0.65 \cdot \text{TokenF1}(a, b) + 0.35 \cdot \text{CharRatio}(a, b)$$
    with a containment floor of `max(0.85, TokenF1)` when one normalized phrase (>= 5 chars) is contained inside the other.
  - Pairs above `--similarity-threshold` (default `0.50`; `--question-threshold` default `0.40`) are matched 1-to-1 in descending score order.
- **Strict exact mode (`--strict-exact`):** Requires normalized exact string equality (`similarity = 1.0`).

**Component matching targets:**
- **Confirmed:** Matches predicted `requirement` against expected `requirement`, *and* enforces exact quote grounding (see Section 3.3).
- **Unclear:** Matches predicted `phrase` against expected `phrase`.
- **Missing:** Matches predicted missing-field string against expected missing-field string.

## 3. Metric Definitions & Formulas

### 3.1 Per-Class Precision, Recall, and F1

Computed separately for **Confirmed**, **Unclear**, and **Missing** using micro-averaged TP, FP, and FN sums across all evaluated cases:

$$\text{Precision}_c = \frac{TP_c}{TP_c + FP_c}, \quad \text{Recall}_c = \frac{TP_c}{TP_c + FN_c}, \quad F1_c = \frac{2 \cdot \text{Precision}_c \cdot \text{Recall}_c}{\text{Precision}_c + \text{Recall}_c}$$

If a denominator is zero, the metric defaults to `0.0` (with `support = TP_c + FN_c` reported alongside it so zero-support classes are transparent).

> **Important BriefReady rule for Confirmed TP:** A predicted Confirmed item counts as a True Positive (`TP`) **only** if it both matches an expected Confirmed requirement **and** includes a valid exact quote in `client_message`. Any Confirmed prediction without a valid quote is counted as a False Positive (`FP`) and flagged as a false confirmation.

### 3.2 Macro F1 Score

$$\text{Macro F1} = \frac{F1_{\text{Confirmed}} + F1_{\text{Unclear}} + F1_{\text{Missing}}}{3}$$

Because `unclear` appears in only 7 of the 100 cases (8 items total), `Macro F1` weights `unclear` performance equally with `confirmed` and `missing`, preventing high-volume classes from hiding ambiguity-detection failures. Note that on small category or difficulty slices where `unclear` has zero gold support (`TP=0, FN=0`) and zero predictions (`FP=0`), `zero_division=0.0` assigns `Unclear F1 = 0.0`, capping 3-class `Macro F1` at `0.6667` for that slice.

### 3.3 Quote-Grounding Validity

Checks whether each predicted Confirmed item's `quote` is non-empty and an exact substring of `client_message`:

$$\text{Quote-Grounding Validity} = \frac{\text{Predicted Confirmed items with exact substring quote in } \text{client\_message}}{\text{All predicted Confirmed items}}$$

Returned as `null` (`N/A`) if zero Confirmed items are predicted. A secondary diagnostic (`whitespace_normalized_match`) is also recorded per item to distinguish minor spacing differences from fabricated quotes.

### 3.4 False-Confirmation Rate

Measures how often BriefReady falsely presents an assumption, inference, or ungrounded statement as Confirmed:

$$\text{False-Confirmation Rate} = \frac{\text{False Confirmations}}{\text{All predicted Confirmed items}}$$

Each false confirmation is categorized into one of three failure types:
1. `ungrounded_quote`: Matches an expected requirement semantically, but lacks a valid exact substring quote in `client_message`.
2. `unsupported_claim`: Has a substring quote from `client_message`, but the claimed requirement is not in expected Confirmed (e.g., an inference or an `unclear` item promoted to Confirmed).
3. `ungrounded_and_unsupported`: Neither backed by an exact quote nor matching any expected Confirmed item.

### 3.5 Missing-Information Detection Performance

Evaluated via `Precision`, `Recall`, `F1`, and `Support` on the `missing` class (`missing_information_detection` in the JSON report). High precision ensures the tool does not overwhelm users with irrelevant gaps; high recall ensures critical omissions (budget, deadline, permissions, data sources) are surfaced.

### 3.6 Follow-up Question Relevance

Automated evaluation provides three reproducible proxy metrics (complementing human evaluation recommended in the Excel `Metrics` sheet):

- **Question Relevance Rate:**
  $$\frac{\text{Predicted questions matching an expected question OR addressing an actual unclear/missing gap}}{\text{Total predicted questions}}$$
- **Expected Question Recall:**
  $$\frac{\text{Expected questions matched by at least one predicted question}}{\text{Total expected questions}}$$
- **Gap Coverage Rate:**
  $$\frac{\text{Unique expected unclear/missing items addressed by at least one predicted question}}{\text{Total expected unclear + missing items}}$$

A question "addresses a gap" if it contains the normalized gap phrase or shares normalized content tokens with an expected `missing` field or `unclear` phrase.

### 3.7 Case Exact Match Rate

$$\text{Case Exact Match Rate} = \frac{\text{Cases with } FP=0, FN=0 \text{ across Confirmed/Unclear/Missing AND } 0 \text{ ungrounded quotes}}{\text{Total evaluated cases}}$$

## 4. Dataset Split Protocol

The 100 cases are partitioned using `generate_splits(cases, seed=42)` in [`evaluation/compare_outputs.py`](../evaluation/compare_outputs.py) and stored in [`dataset/splits.json`](../dataset/splits.json):

- **`dev` (70 cases):** Prompt engineering, rule refinement, and error analysis.
- **`validation` (15 cases):** Threshold selection, model/prompt comparison, and regression checks.
- **`test` (15 cases):** Strictly held-out final evaluation only.

Stratification guarantees all 9 project categories and at least one `unclear`-containing case appear in every split (`dev`: 5 unclear cases, `validation`: 1, `test`: 1).
