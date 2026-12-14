# BriefReady Intelligence Hub upgrade

This upgrade adds an **Intelligence Hub** to the existing workspace while preserving the current layout, input flow, API calls, saved briefs, output page and right-side chat panel.

## Added workspace capabilities

- **Project readiness score**: a transparent checklist-based indicator for budget, deadline, audience/user volume, platform, integrations and acceptance criteria.
- **Risk analysis**: rule-based flags for scope gaps, payment, healthcare data, delivery tracking, scale and AI usage.
- **Technology recommendations**: domain-aware starter stack suggestions.
- **Budget and effort planning**: illustrative range calculated from extracted requirement/checklist counts and editable assumptions in code.
- **Requirement traceability**: continues to show each extracted requirement with the source quote from the original request.
- **Conflict detector**: checks a small set of common contradictory wording patterns.
- **Scope change detector**: compares a pasted change request against the original request and highlights new keywords.
- **Change impact guide**: prompts review of schedule, cost, architecture, quality and dependencies.
- **Meeting notes assistant**: paste notes/transcript text to extract likely decisions and follow-ups.
- **Developer handover export**: exports requirements, suggested stack, risks and checklist.
- **Client questionnaire answer capture**: record answers against generated questions and copy the Q&A.
- **Review state**: internal approval/review status and notes.
- **Existing version history**: retained; snapshots are created when saving drafts.

## Important limitations (not production integrations)

This is a practical in-app prototype, not a claim that every workflow is backed by an external service:

- The analysis engine is deterministic/rule-based. It is not a live Gemini/OpenAI LLM.
- Readiness, conflict, risk and scope checks use transparent keyword/pattern heuristics; they can miss semantic meaning and require human review.
- Scope comparison is keyword-based, not semantic diff.
- Budget and effort figures are illustrative assumptions, not quotations or guaranteed predictions.
- Meeting assistant accepts pasted text only. It does not record audio, transcribe audio, or ingest WhatsApp/email/PDF files.
- Client approval is an internal local workspace state. There is no external client portal, invite link, e-signature or email/SMS notification.
- Questionnaire answers are held in the current browser session; they are not yet persisted as a separate database entity.
- The approval state, notes, and meeting summary are not yet stored in Neon/PostgreSQL.
- Real-time collaboration, role-based accounts, secure document upload, payment/vendor integrations and scheduled notifications need separate production implementation.

## Files changed

- `frontend/src/App.tsx` — Intelligence Hub, derived analysis, scope comparison, meeting notes, questionnaire, handover and review UI.
- `frontend/src/styles.css` — responsive styling for the Intelligence Hub.
- `INTELLIGENCE_HUB_NOTES.md` — this guide.

## Run locally

Backend (from `backend/`):
```powershell
uvicorn app.main:app --reload
```

Frontend (from `frontend/`, in a second terminal):
```powershell
npm install
npm run dev
```

The current environment's `npm run build` could not complete because the supplied `node_modules` folder is missing several `@types` packages (including React type definitions). The edited TSX was checked for syntax diagnostics and had none. Reinstall dependencies with `npm install` before running a full production build.
