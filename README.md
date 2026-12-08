<<<<<<< HEAD
# BriefReady — Integrated Frontend + Backend + AI + SQL

This package combines the supplied React frontend, existing FastAPI backend, Mokshagna's AI analysis module, and the PostgreSQL SQL handoff.

## Project layout

- `frontend/` — supplied React + TypeScript + Vite UI
- `backend/app/` — existing FastAPI backend and routes
- `backend/briefready_ai/` — integrated AI analysis package
- `backend/ai_module_reference/` — AI module tests and original integration notes
- `sql_handoff/` — supplied PostgreSQL schema, indexes, queries and documentation

## 1. Create the PostgreSQL database

In pgAdmin, create a database named `briefready`.

Open the Query Tool for that database and run these files in order:

1. `sql_handoff/schema.sql`
2. `sql_handoff/indexes.sql`

`schema.sql` already includes the compatibility `projects` table used by the existing backend. `backend_compatibility.sql` is provided as a standalone compatibility script; do not run it unless you need to recreate/check that table.

`queries.sql` contains example/demo SQL operations. It is not an application migration and should not be run as part of normal startup.

## 2. Configure and start the backend

Open a terminal in `backend/`:

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set the PostgreSQL password in `DATABASE_URL`:

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/briefready
FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Start FastAPI from the `backend/` directory:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Check:
- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/docs`

The integrated AI endpoint is:

`POST http://127.0.0.1:8000/api/v1/ai/analyze`

Request body:

```json
{
  "request_text": "Build a website with a services section and a contact form. Make it modern and quick."
}
```

The AI router is registered with the existing FastAPI application. No second FastAPI app is created.

## 3. Configure and start the frontend

Open another terminal in `frontend/`:

```powershell
npm install
```

Copy `.env.example` to `.env` and set:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start:

```powershell
npm run dev
```

Open the Vite URL, usually `http://localhost:5173`.

## 4. What is connected

- The frontend Analyse action calls `/api/v1/ai/analyze`.
- The request uses the AI module's required `request_text` field.
- Confirmed items display their exact `source_quote`.
- Unclear and missing items are mapped from the AI module's structured evidence objects.
- The structured editable brief is formatted for the existing brief editor.
- Checklist items and prioritised client questions are mapped into the existing UI.
- Backend CORS origins can be configured through `FRONTEND_ORIGINS`.

## 5. Important limitations to be aware of

- The supplied sign-in screen is still preview-only. The supplied backend and SQL handoff do not include a completed registration/login API, password verification flow, or token-based authentication. Do not use it as secure production authentication.
- The SQLAlchemy persistence layer and workspace endpoints are included for saving analyses, listing saved analyses, updating checklist completion and versioning edited briefs. The save endpoint currently requires a matching user row in `users`; the frontend sign-in is still preview-only, so user registration/authentication and automatic frontend save/retrieval remain to be completed before this is a fully end-to-end persisted application.
- The AI module is a deterministic, English-only rules prototype, not a hosted LLM. It keeps vague/missing information unresolved and grounds confirmed items in exact client wording.
- PostgreSQL must be created and the SQL schema applied before relying on relational persistence. The existing legacy `/api/v1/analysis` routes remain present separately from the new `/api/v1/ai/analyze` endpoint.

## 6. AI module tests

From `backend/` after installing requirements:

```powershell
python -m pytest ai_module_reference/tests -q
```

The tests check exact-quote grounding, vague-term handling, missing-field visibility and non-invention in the brief.

## Additional workspace module

The feature-rich workspace from the supplied complete-website project is included at
`frontend/public/workspace.html`. Start the Vite frontend and open
`http://localhost:5173/workspace.html` to access its Overview, New Brief, My Briefs,
Client Questions, Deliverables, Review & Approval, Version History, and Settings screens.
The module's visual variables have been adapted to the main project's neutral grey palette.

Note: the module uses the API paths implemented by its source project. Check endpoint
compatibility with this integrated backend before relying on every action; the original
React application and backend have been retained unchanged.
=======
# BriefReady
>>>>>>> origin/main
