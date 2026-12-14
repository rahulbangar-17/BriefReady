# BriefReady integrated workspace + data evaluation

This package keeps the full workspace frontend with its eight sidebar sections and the generated Output view, and includes the separate `BriefReady_Data_Evaluation` project.

## Frontend
From `frontend/` run `npm install` then `npm run dev`. The React workspace contains Overview, New Brief, My Briefs, Client Questions, Deliverables, Review & Approval, Version History, Settings, and Generated Output.

## Backend
From `backend/` run `python -m uvicorn app.main:app --reload`. Keep your local `.env` file private; it is intentionally not included in this ZIP.

## Data evaluation
From the project root, install evaluation dependencies with `python -m pip install -r BriefReady_Data_Evaluation/requirements.txt`. Inspect the dataset with `python BriefReady_Data_Evaluation/evaluation/evaluate.py --inspect-dataset`. Run the supplied sample validation with `python BriefReady_Data_Evaluation/evaluation/evaluate.py --predictions BriefReady_Data_Evaluation/sample_data/sample_predictions.json --split validation`.

## Feature boundaries
The evaluation package evaluates model outputs; it does not train or fine-tune the AI model. Some workspace features (such as demo profile, review actions, and version metadata) are browser-local in this version; project persistence uses the existing backend routes where implemented. Review the UI notes before treating every action as database-backed.

## Backend + Neon deployment update
See [`DEPLOYMENT_SETUP.md`](./DEPLOYMENT_SETUP.md) for the current FastAPI/Neon/Vercel environment variables, API endpoints, persistence behavior, and deployment steps. The bundled analysis engine remains rules-based until an external LLM provider key is configured.
