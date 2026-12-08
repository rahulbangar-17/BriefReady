# BriefReady Frontend

React + TypeScript + Vite + Tailwind CSS frontend for the BriefReady project.

## Run locally

1. Install Node.js (LTS).
2. Open this folder in VS Code.
3. Open the terminal in this folder and run:

```bash
npm install
```

4. Copy `.env.example` to `.env` and set your FastAPI URL:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

5. Start the frontend:

```bash
npm run dev
```

Open the local URL printed by Vite (usually http://localhost:5173).

## Backend connection

The Analyse button sends a POST request to:

`{VITE_API_BASE_URL}/api/analyse`

The frontend accepts common response field names and displays confirmed, unclear, missing, brief, checklist and questions. If your backend uses a different route or response schema, update `src/lib/api.ts` to match it.

If the backend is not connected, the app displays a clearly labelled demo result so you can preview the UI. The demo data is not a real AI analysis.

## Features

- Paste a raw client request and analyse it
- Confirmed requirements with source quotes
- Unclear statements and missing information
- Editable project brief
- Deliverables checklist
- Prioritised client questions
- Copy and print / save as PDF
- Responsive dashboard layout

## Sign-in screen

The app starts with a monochrome sign-in page and a short product introduction. The current sign-in is a frontend preview that accepts any non-empty email and password; it is not secure authentication. Connect the form handler in `src/App.tsx` to your FastAPI/JWT login endpoint before using real accounts.


## Page flow

The app opens on a dedicated sign-in screen. After submitting the sign-in form, it shows the BriefReady homepage. The Continue button scrolls down to the AI workspace on that same page. Sign-in is currently frontend preview validation only; connect it to your FastAPI/JWT authentication endpoint for real accounts.
