# BriefReady Evaluation Report

- **Generated (UTC):** 2026-12-08T17:21:47.675185+00:00
- **Dataset:** `C:\Users\asram\OneDrive\Desktop\BriefReady_Data_Evaluation\dataset\BriefReady_100_Evaluation_Cases.xlsx`
- **Predictions:** `sample_data\sample_predictions.json`
- **Split evaluated:** `validation` (15 cases)
- **Matching mode:** semantic/token (threshold=0.5, question_threshold=0.4)

## 1. Per-Class Classification Performance

| Class | TP | FP | FN | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Confirmed | 47 | 3 | 1 | 48 | 0.9400 | 0.9792 | 0.9592 |
| Unclear | 1 | 0 | 0 | 1 | 1.0000 | 1.0000 | 1.0000 |
| Missing | 87 | 0 | 2 | 89 | 1.0000 | 0.9775 | 0.9886 |

- **Macro F1:** **0.9826**

## 2. Grounding, Safety & Question Quality

| Metric | Value | Details |
|---|---|---|
| Quote-grounding validity | 96.00% | 48 / 50 predicted Confirmed items had exact source quotes |
| False-confirmation rate | 6.00% | 3 false confirmations (ungrounded only: 1, unsupported claim: 1, both: 1) |
| Missing-info F1 | 0.9886 | Precision: 1.0000, Recall: 0.9775 |
| Question relevance rate | 96.67% | 29 / 30 predicted questions address real gaps or expected questions |
| Expected question recall | 96.67% | 29 / 30 expected questions matched |
| Gap coverage rate | 46.67% | 42 / 90 expected unclear/missing gaps addressed |
| Case exact match | 80.00% | 12 / 15 cases matched all classes with valid quotes |

## 3. Breakdown by Difficulty

| Difficulty | Cases | Macro F1 | Confirmed F1 | Unclear F1 | Missing F1 | False-Conf Rate |
|---|---:|---:|---:|---:|---:|---:|
| easy | 4 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.00% |
| hard | 1 | 0.5697 | 0.8000 | 0.0000 | 0.9091 | 33.33% |
| medium | 10 | 0.6502 | 0.9589 | 0.0000 | 0.9916 | 5.41% |

## 4. Breakdown by Category

| Category | Cases | Macro F1 | Confirmed F1 | Missing F1 | Quote Validity | False-Conf Rate |
|---|---:|---:|---:|---:|---:|---:|
| branding_design | 2 | 0.6667 | 1.0000 | 1.0000 | 100.00% | 0.00% |
| content_writing | 1 | 0.6667 | 1.0000 | 1.0000 | 100.00% | 0.00% |
| data_dashboard | 2 | 0.6667 | 1.0000 | 1.0000 | 100.00% | 0.00% |
| ecommerce | 2 | 0.6265 | 0.9231 | 0.9565 | 85.71% | 14.29% |
| events_translation_misc | 1 | 0.6667 | 1.0000 | 1.0000 | 100.00% | 0.00% |
| marketing_social | 2 | 0.6667 | 1.0000 | 1.0000 | 100.00% | 0.00% |
| mobile_app | 2 | 0.6265 | 0.9231 | 0.9565 | 100.00% | 14.29% |
| video_audio | 1 | 0.6667 | 1.0000 | 1.0000 | 100.00% | 0.00% |
| web_design | 2 | 0.9524 | 0.8571 | 1.0000 | 85.71% | 14.29% |

## 5. Flagged False Confirmations

### BR005 (web_design / medium)
- **[ungrounded_quote]** `Build a personal portfolio` — quote: `Build personal portfolio`

### BR014 (mobile_app / medium)
- **[unsupported_claim]** `Support iOS and Android devices` — quote: `Build a field-service app`

### BR030 (ecommerce / hard)
- **[ungrounded_and_unsupported]** `Project budget is $2,000` — quote: `Budget is $2,000`
