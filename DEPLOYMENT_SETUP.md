# BriefReady deployment and integration

## What is now connected

- React calls `POST /api/v1/ai/analyze` for live analysis. Network/API errors are shown as errors; the UI no longer silently substitutes demo output.
- `POST /api/v1/projects/save` stores the original request, full structured analysis, brief and checklist state.
- `GET /api/v1/projects` restores saved projects when the workspace is reopened.
- `GET /api/v1/projects/{id}` retrieves one project.
- `PUT /api/v1/projects/{id}` updates the editable analysis and checklist state.
- `DELETE /api/v1/projects/{id}` deletes a saved project.
- Neon URLs (`postgres://`, `postgresql://`) are normalized for psycopg 3 and SSL is required by default.
- `/health` checks the database connection, not just whether the API process is running.
- Existing `projects` tables are upgraded with the `analysis_result` column at startup.

## 1. Deploy the backend

Create a Vercel project with **Root Directory = `backend`**. The included `backend/vercel.json` exposes the FastAPI app in `app/main.py`.

Add these Vercel Environment Variables for Production (and Preview if used):

- `DATABASE_URL`: paste the Neon connection string. Use the pooled connection string from Neon if available. It should include `sslmode=require`.
- `FRONTEND_ORIGINS`: the exact frontend origin, for example `https://your-frontend.vercel.app`. Do not add a trailing slash.

Deploy, then test:
- `https://YOUR-BACKEND.vercel.app/`
- `https://YOUR-BACKEND.vercel.app/health`
- `https://YOUR-BACKEND.vercel.app/docs`

`/health` should return `{"status":"healthy","database":"connected"}`.

## 2. Deploy the frontend

Create a Vercel project with **Root Directory = `frontend`** and Framework Preset = Vite.

Set `VITE_API_BASE_URL` to the backend origin only, for example:
`https://your-backend.vercel.app`

Redeploy the frontend after setting the variable. Vite variables are embedded at build time.

## 3. Database notes

The API creates its SQLAlchemy tables on startup. It also adds `analysis_result` to the older `projects` table when that column is missing. For a fresh Neon database, no manual SQL is required for the app's current ORM tables.

The separate `sql_handoff/schema.sql` is retained for the relational handoff schema (users, client requests, requirement items, briefs, versions, checklist items and questions). The current React workspace persistence uses the `projects` table so it does not require a demo user or a login record.

## 4. AI capability boundary

The bundled `briefready_ai` engine is a deterministic, rule-based English prototype, not a hosted LLM. It returns evidence-backed confirmed items, unclear statements, missing fields, an editable brief, prioritised questions and a checklist. It intentionally avoids claiming LLM capability. A hosted model integration requires an API provider and secret key; none was included in the uploaded project, so no external AI provider has been activated.

## 5. Local run

Backend (PowerShell, from `backend`):
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend (from `frontend`):
```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Set `VITE_API_BASE_URL=http://127.0.0.1:8000` in `frontend/.env`.
