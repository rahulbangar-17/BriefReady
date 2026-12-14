# BriefReady Annotation Guide

This document preserves and documents the annotation specification defined in the `Annotation Guide` sheet of [`BriefReady_100_Evaluation_Cases.xlsx`](../dataset/BriefReady_100_Evaluation_Cases.xlsx), together with structural observations from inspecting all 100 labelled evaluation cases.

## 1. Purpose & Core Principle

The dataset is an initial English-only synthetic evaluation benchmark for assessing BriefReady's classification and question-generation pipeline across four components:

1. **Confirmed information** (`expected_confirmed_json`)
2. **Unclear information** (`expected_unclear_json`)
3. **Missing information** (`expected_missing_json`)
4. **Follow-up questions** (`expected_questions_json`)

**Governing rule:** Never present assumptions as confirmed facts. Every confirmed item must be backed by an exact supporting quote copied from `client_message`.

## 2. Dataset Overview (Observed Structure)

- **Workbook file:** `dataset/BriefReady_100_Evaluation_Cases.xlsx`
- **Sheets:** `100 Test Cases`, `Annotation Guide`, `Metrics`
- **Total cases:** 100 (`BR001`–`BR100`)
- **Columns in `100 Test Cases`:**
  - `case_id` — unique identifier (`BR001` to `BR100`)
  - `category` — 9 distinct category labels (`web_design`: 11, `mobile_app`: 11, `ecommerce`: 11, `content_writing`: 11, `branding_design`: 11, `video_audio`: 11, `marketing_social`: 11, `data_dashboard`: 11, `events_translation_misc`: 12; note that the workbook's `Annotation Guide` sheet describes these as spanning 10 broad project domains, grouped into 9 category keys in the table)
  - `difficulty` — `easy` (32), `medium` (35), `hard` (33)
  - `client_message` — raw client request text
  - `expected_confirmed_json` — JSON array of `{"requirement": str, "quote": str}` (330 items total)
  - `expected_unclear_json` — JSON array of `{"phrase": str, "reason": str}` (8 items across 7 cases: `BR001`, `BR002`, `BR003`, `BR008`, `BR009`, `BR013`, `BR031`)
  - `expected_missing_json` — JSON array of strings (598 items total)
  - `expected_questions_json` — JSON array of strings (201 questions total)

## 3. Component Definitions & Rules

### 3.1 Confirmed Information
- **Definition:** Only information explicitly stated by the client.
- **Required schema:** `{"requirement": "<explicit requirement>", "quote": "<exact substring from client_message>"}`.
- **Quote validation rule:** Every `quote` must be an exact substring of `client_message` (programmatically verified: 330/330 gold quotes in the provided workbook pass exact substring validation).
- **Important dataset note:** In `BR001`–`BR090`, gold `quote` values contain the full `client_message` sentence (noted in the Excel `Annotation Guide` as intentionally conservative broad quotes to be refined during human annotation review). In `BR091`–`BR100`, gold `quote` values contain tighter phrase-level spans. Neither format has been altered in `BriefReady_100_Evaluation_Cases.xlsx`.

### 3.2 Unclear Information
- **Definition:** A stated phrase or instruction with multiple plausible interpretations, subjective wording, missing operational detail, or contradiction.
- **Required schema:** `{"phrase": "<ambiguous phrase from client_message>", "reason": "<explanation of ambiguity>"}`.
- **Tentative wording:** Language such as *might*, *maybe*, or *could* does not establish a confirmed deliverable.
- **Contradictions:** Preserve conflicting statements and flag the conflict as `unclear`; do not silently pick one interpretation.

### 3.3 Missing Information
- **Definition:** A relevant brief field not supplied by the client, evaluated against a consistent project-type brief template (e.g., `budget`, `deadline`, `hosting`, `brand assets`, `target audience`, `data source`).
- **Required schema:** List of field/topic strings (e.g., `["budget", "hosting", "deadline"]`).
- **Rule:** Do not invent missing requirements as confirmed facts; only flag genuine template/operational gaps absent from `client_message`.

### 3.4 Follow-up Questions
- **Definition:** Prioritized clarification questions intended for the client before work begins.
- **Rule:** Questions should address actual information gaps (`unclear` phrases or `missing` fields) rather than repeating confirmed items or asking generic questions.

## 4. Dataset Hygiene & Limitations

- **Preserve ground truth:** Do not modify expected answers in `BriefReady_100_Evaluation_Cases.xlsx` without documenting the reviewer decision and rationale.
- **Human review:** Synthetic starter labels should undergo domain-reviewer verification before formal external benchmarking.
- **Scope limitation:** All 100 cases are English-only synthetic client requests; missing-field labels should stay aligned with the production BriefReady brief template.
- **Train/Validation/Test separation:** Follow [`splits.json`](../dataset/splits.json) (`70 dev / 15 validation / 15 held-out test`, `random_seed = 42`). Never use the 15 `test` cases to tune prompts, rules, or thresholds.
