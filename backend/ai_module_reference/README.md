# BriefReady AI Engine — V. Mokshagna

Standalone AI/NLP module for the BriefReady Round 2 prototype.

## Ownership boundary

This folder owns only the AI analysis layer:
- Confirmed / unclear / missing classification
- Exact-quote grounding for confirmed items
- Editable brief draft
- Deliverables checklist
- Prioritised client questions

It does not own authentication, database persistence, frontend UI, user accounts,
revision history, or deployment. Those remain with the other team modules.

## Core safety rule

A confirmed item is emitted only when the engine can attach the exact original
sentence as `source_quote`. A vague sentence is not promoted to confirmed.
Missing details are represented as unresolved fields and are not invented in
the brief. This prototype uses deterministic English rules and does not call an
external LLM API.

## Files

```text
briefready_mokshagna_ai/
├── briefready_ai/
│   ├── __init__.py
│   ├── engine.py
│   ├── router.py
│   └── schemas.py
├── tests/
│   └── test_engine.py
├── requirements.txt
└── README.md
```

## Run independently

From this directory:

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# If PowerShell blocks activation, use:
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest
```

Start a small test API by creating `dev_app.py`:

```python
from fastapi import FastAPI
from briefready_ai.router import router

app = FastAPI(title="BriefReady AI")
app.include_router(router)
```

Then run:

```bash
uvicorn dev_app:app --reload
```

Open `http://127.0.0.1:8000/docs` and test `POST /api/v1/ai/analyze`.

## Integrate into Poojitha's FastAPI backend

Copy this `briefready_ai/` package into the backend source tree, install the
dependencies in `requirements.txt`, then register the router in the existing
FastAPI application:

```python
from briefready_ai.router import router as ai_router
app.include_router(ai_router)
```

Do not create a second FastAPI app in the integrated project. Register the
router with the existing app. If the backend uses a different API prefix,
coordinate the prefix with the frontend before changing it.

The pure service can also be called without HTTP:

```python
from briefready_ai.engine import analyze_request
result = analyze_request("Build a website with a services section.")
```

## API contract

`POST /api/v1/ai/analyze`

Request:

```json
{
  "request_text": "Build a website with a services section and a contact form. Make it modern and quick."
}
```

Response shape:

```json
{
  "original_request": "original client text",
  "confirmed": [
    {
      "text": "Build a website with a services section and a contact form.",
      "status": "confirmed",
      "source_quote": "Build a website with a services section and a contact form.",
      "reason": "This requirement is explicitly stated in the client's wording."
    }
  ],
  "unclear": [],
  "missing": [],
  "brief": {
    "project_overview": "Draft based only on confirmed details",
    "deliverables": [],
    "scope_notes": [],
    "unresolved_fields": [],
    "definition_of_done": "To be confirmed with the client."
  },
  "checklist": [],
  "questions": [],
  "confidence_note": "..."
}
```

The example above illustrates the response structure; actual values are generated
from the submitted request. `source_quote` is `null` for missing information.

### Status mapping for Sudeshna's React UI

| API collection | UI label | Suggested visual |
|---|---|---|
| `confirmed[]` | Confirmed | Green |
| `unclear[]` | Unclear | Amber |
| `missing[]` | Missing | Grey/red |
| `checklist[]` | Deliverables checklist | Checkbox + status |
| `questions[]` | Client questions | Priority label |

The frontend should render the exact `source_quote` beside confirmed and unclear
items. The brief fields are editable client-side; edits should be sent to the
backend's brief-save endpoint owned by the backend team.

## Example request for the demo

```text
Hey, can you build us a quick website? Nothing fancy, just something modern
that shows our services and lets people contact us. Should be quick, right?
```

Expected behaviour:
- The website/services/contact intent is surfaced as confirmed only where a
  concrete phrase can be quoted.
- "quick", "nothing fancy", and "modern" are flagged as unclear.
- Pages, budget, deadline, revisions, content ownership, audience, hosting,
  and acceptance criteria remain unresolved when absent.
- Questions are generated to obtain those decisions.

## Known limitations to disclose to judges

- English-only heuristic prototype; not a full semantic NLP model.
- Pattern matching may miss unusual phrasing or flag context-dependent words.
- The module intentionally favours visible uncertainty over unsupported claims.
- No external model, database, authentication, or persistence is included here.
- Human review/editing is required before a brief is sent to a client.

## Contribution statement

**V. Mokshagna — AI Engineer:** implemented the classification engine, exact-quote
grounding guardrail, editable brief draft, deliverables checklist, prioritised
client questions, API adapter, and automated tests.

Disclose AI assistance and third-party libraries according to the event's
submission-integrity rules. Confirm the official build window and ensure the
team's commits accurately reflect work completed during that window.
