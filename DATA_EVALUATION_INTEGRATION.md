# Data Evaluation integration

The `BriefReady_Data_Evaluation/` folder has been added as a sibling module inside the main `BriefReady-Integrated/` project. The React frontend, FastAPI backend, SQL handoff files, and their source files are retained.

## Run the evaluation module

Open PowerShell in the project root (the folder containing `backend`, `frontend`, and `BriefReady_Data_Evaluation`).

Install its separate dependency:

```powershell
python -m pip install -r BriefReady_Data_Evaluation/requirements.txt
```

Inspect the 100-case benchmark:

```powershell
python BriefReady_Data_Evaluation/evaluation/evaluate.py --inspect-dataset
```

Run the included sample predictions on validation:

```powershell
python BriefReady_Data_Evaluation/evaluation/evaluate.py --predictions BriefReady_Data_Evaluation/sample_data/sample_predictions.json --split validation
```

Run the evaluation unit tests:

```powershell
python -m unittest discover -s BriefReady_Data_Evaluation/tests -v
```

To evaluate real BriefReady outputs, export them to the prediction JSON schema documented in `BriefReady_Data_Evaluation/README.md`, then pass that JSON file with `--predictions`.

## Important boundaries

- This is a separate evaluation/benchmark module. It does not automatically train or fine-tune the AI model.
- It does not add a new frontend sidebar tab or alter application navigation.
- It does not modify PostgreSQL schema or application runtime behaviour.
- Evaluation dependencies are separate from `backend/requirements.txt`.
- The sample predictions are fixtures for testing the evaluation pipeline, not live application output.

## Local configuration

For safety, this ZIP does not include `backend/.env`, local SQLite database files, installed `node_modules`, or Python cache folders. Create your local `backend/.env` from `backend/.env.example` and enter your own database credentials. Do not share the `.env` file.
