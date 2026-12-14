# BriefReady – Intelligent Client Requirement Analysis and Project Brief Generation Platform

## 1. Project Overview

BriefReady is a web-based application designed to transform unstructured, vague, and incomplete client requests into structured and understandable project briefs. It aims to simplify the initial stages of software development by helping developers, project managers, and teams understand client expectations before starting implementation.

In many software projects, clients communicate their requirements through informal descriptions. These descriptions may contain incomplete information, ambiguous statements, or unclear expectations regarding functionality, design, features, and deliverables. Development teams must spend considerable time interpreting these requests and communicating with clients to clarify missing details.

BriefReady addresses this challenge by providing a structured requirement-analysis workflow. Users can submit a project description, analyse the request, identify confirmed requirements, highlight unclear information, generate clarification questions, and organize the findings into an editable project brief.

The project integrates a React frontend, a FastAPI backend, an AI-assisted analysis module, and a PostgreSQL database. It also includes a separate Data Evaluation module containing labelled examples, evaluation scripts, documentation, and validation reports.

The primary goal is to improve requirement clarity, reduce misunderstandings, and provide a more organized starting point for software project planning.

## 2. Problem Statement

At the beginning of a software project, clients often describe their ideas without providing complete technical or functional specifications.

For example, a client might say:

> "I want a modern website that is fast, attractive, and easy to use."

Although this statement communicates a general expectation, it does not identify the required pages, user roles, specific functionality, integrations, content requirements, or measurable performance expectations.

If developers begin implementation without clarifying these details, they may make assumptions that do not match the client's actual expectations.

This can result in:

- Incomplete project requirements.
- Miscommunication between clients and development teams.
- Repeated clarification discussions.
- Unclear project scope.
- Missing functionality and deliverables.
- Unexpected changes during development.
- Increased development time and rework.

BriefReady aims to make these uncertainties visible by analysing the client's original description and separating confirmed information from unclear or missing requirements.

## 3. Project Objectives

The main objectives of BriefReady are:

1. Accept natural-language client project descriptions.
2. Extract and organize confirmed project requirements.
3. Identify ambiguous or unclear statements.
4. Highlight missing information that requires client confirmation.
5. Generate relevant questions for clients.
6. Create structured and editable project briefs.
7. Organize deliverables and checklist information.
8. Provide a workspace for reviewing project information.
9. Support project data persistence through PostgreSQL.
10. Provide an evaluation framework for assessing requirement-analysis outputs.

## 4. Key Features and Modules

### 4.1 Client Request Analysis

The analysis module accepts a natural-language description from the client and processes it through the backend analysis functionality.

The system identifies meaningful information in the submitted request and organizes the results into structured categories. This helps users understand the client's expectations without relying entirely on manual interpretation.

### 4.2 Requirement Classification

BriefReady organizes extracted information into the following categories:

- **Confirmed Requirements:** Information explicitly supported by the client's original request.
- **Unclear Requirements:** Statements that require further explanation.
- **Missing Information:** Important project details that have not been provided.
- **Client Questions:** Questions generated to obtain additional information from the client.

Confirmed requirements are associated with their original source quotations through the `source_quote` information. This helps users understand the evidence behind extracted requirements.

### 4.3 Structured Project Brief Generation

The platform organizes analysis results into a structured and editable brief. Instead of presenting only the original client description, the system formats available information into a clearer project representation.

Users can review and modify the generated content before using it for project planning.

### 4.4 Workspace Module

The integrated workspace provides a dedicated interface for organizing project-related activities.

It includes the following sections:

- **Overview:** Main workspace entry point.
- **New Brief:** Area for creating and analysing new project requests.
- **My Briefs:** Area for accessing brief information.
- **Client Questions:** Displays questions requiring clarification.
- **Deliverables:** Organizes project deliverable information.
- **Review & Approval:** Provides an interface for reviewing project information.
- **Version History:** Provides an interface for managing brief revisions.
- **Settings:** Contains workspace configuration options.

The workspace is available through `frontend/public/workspace.html`.

Some workspace actions may require additional API compatibility work before they can be relied upon as fully integrated backend operations.

### 4.5 AI Analysis Module

The AI analysis package is located in `backend/briefready_ai/`.

It is integrated into the existing FastAPI application and provides structured analysis through the following endpoint:

`POST /api/v1/ai/analyze`

The request uses the `request_text` field to receive the client's project description.

The current implementation is a deterministic, English-only, rules-based prototype rather than a hosted large language model.

It is designed to:

- Identify supported requirements.
- Keep vague information unresolved.
- Highlight missing details.
- Generate structured evidence objects.
- Avoid inventing unsupported project requirements.

The analysis router is registered with the existing FastAPI application rather than creating a separate FastAPI application.

### 4.6 PostgreSQL Database Integration

BriefReady includes a PostgreSQL SQL handoff and SQLAlchemy persistence layer.

The database schema includes tables for project and requirement-related information, including users, projects, client requests, requirements, briefs, brief versions, checklist items, and client questions.

The SQL handoff directory contains:

- `schema.sql` – Database table definitions.
- `indexes.sql` – Database index definitions.
- `queries.sql` – Example SQL operations.
- `backend_compatibility.sql` – Standalone compatibility support.
- `README.md` – Database setup instructions.

The backend includes persistence routes and models intended to support saving analyses, listing saved information, updating checklist completion, and maintaining brief versions.

### 4.7 Data Evaluation Module

The project includes a separate Data Evaluation module under `BriefReady_Data_Evaluation/`.

It contains:

- Labelled evaluation examples.
- Dataset split information.
- Annotation guidelines.
- Evaluation methodology documentation.
- Evaluation scripts.
- Metrics implementation.
- Sample prediction data.
- Validation reports.
- Automated tests.

The evaluation scripts are designed to assess analysis outputs against labelled examples and support comparison of system performance.

This module provides a foundation for testing and improving requirement-analysis quality as the application develops.

## 5. System Architecture

BriefReady follows a frontend-backend-database architecture.

**Frontend:** The user interface is built with React, TypeScript, and Vite. It provides the interface for submitting client requests, displaying analysis results, and navigating the workspace.

**Backend:** Python and FastAPI handle incoming requests, application routes, analysis processing, and structured API responses.

**AI Analysis:** The dedicated `briefready_ai` package processes client descriptions and generates structured requirement-analysis results.

**Database:** PostgreSQL stores relational project information, while SQLAlchemy provides the database interaction layer.

**Evaluation:** The separate evaluation module provides datasets, scripts, tests, and reports for assessing the analysis functionality.

### General Processing Workflow

1. The user submits a project description through the frontend.
2. The frontend sends the request to the FastAPI backend.
3. The backend processes the request through the AI analysis functionality.
4. The analysis module identifies confirmed, unclear, and missing information.
5. Structured results are returned to the frontend.
6. The frontend displays the results for review and editing.
7. Relevant information can be handled by the persistence layer when the database and required user records are configured.

## 6. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React |
| Programming Language | TypeScript |
| Development Tool | Vite |
| Styling | CSS and Tailwind CSS configuration |
| Backend | Python |
| Backend Framework | FastAPI |
| API Server | Uvicorn |
| Data Validation | Pydantic |
| ORM | SQLAlchemy |
| Database | PostgreSQL |
| Database Driver | Psycopg |
| PDF Generation | ReportLab |
| Testing | Pytest |
| Version Control | Git and GitHub |

## 7. Project Directory Structure

The main project contains the following directories:

- `frontend/` – React application, frontend components, styles, configuration, and API integration.
- `backend/app/` – FastAPI application, database connections, models, routes, schemas, and services.
- `backend/briefready_ai/` – AI analysis engine, router, and schemas.
- `backend/ai_module_reference/` – AI integration documentation and reference tests.
- `backend/fonts/` – Font files used by document-generation functionality.
- `sql_handoff/` – PostgreSQL schema, indexes, example queries, and database documentation.
- `BriefReady_Data_Evaluation/` – Evaluation datasets, scripts, tests, reports, and methodology documentation.

Additional project documentation is available in the root directory.

## 8. Installation and Execution

### Prerequisites

Install the following software:

- Python
- Node.js and npm
- PostgreSQL
- Git

### Database Setup

Create a PostgreSQL database named `briefready` using pgAdmin or the PostgreSQL command line.

Open the database Query Tool and execute:

1. `sql_handoff/schema.sql`
2. `sql_handoff/indexes.sql`

The compatibility SQL script is provided separately and should only be used when required.

### Backend Setup

Open PowerShell in the `backend/` directory and execute:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and configure the database connection:

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/briefready
FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Replace `YOUR_PASSWORD` with the password configured for your local PostgreSQL user.

Start FastAPI:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API documentation is available at:

`http://127.0.0.1:8000/docs`

### Frontend Setup

Open another PowerShell terminal in the `frontend/` directory.

Install dependencies:

```powershell
npm install
```

Copy `.env.example` to `.env` and configure:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the development server:

```powershell
npm run dev
```

Open the Vite development URL, usually:

`http://localhost:5173`

The additional workspace interface can be accessed at:

`http://localhost:5173/workspace.html`

## 9. AI Module Testing

The AI module includes reference tests for validating important analysis behaviours.

From the `backend/` directory, after installing the requirements, execute:

```powershell
python -m pytest ai_module_reference/tests -q
```

These tests cover exact-quote grounding, vague-term handling, missing-field visibility, and avoiding unsupported information in generated briefs.

The Data Evaluation module also contains its own evaluation scripts and automated tests.

## 10. Current Limitations

BriefReady is currently an integrated development prototype and has several areas requiring further development.

- The AI analysis engine is a deterministic, English-only, rules-based prototype, not a hosted LLM.
- The supplied sign-in screen is preview-only. A complete registration and login API, password verification, and token-based authentication have not been implemented.
- The persistence layer and workspace endpoints are included, but the save endpoint requires a matching user record in the `users` table.
- Automatic frontend saving and retrieval require further integration.
- The workspace module uses API paths from its source project, so compatibility with the integrated backend must be checked before relying on every action.
- PostgreSQL must be configured and the supplied schema applied before relational persistence can be used.

The original legacy `/api/v1/analysis` routes remain present separately from the integrated `/api/v1/ai/analyze` endpoint.

## 11. Future Enhancements

Potential future improvements include:

- Integration with advanced language models.
- Improved natural-language understanding.
- Support for additional languages.
- Complete user authentication and authorization.
- Full frontend-to-backend persistence integration.
- Improved client collaboration and approval workflows.
- More advanced brief version management.
- Enhanced PDF and document exports.
- Expanded evaluation datasets and testing.
- Secure cloud deployment and production monitoring.

## 12. Conclusion

BriefReady provides an integrated foundation for analysing client requirements and converting informal project descriptions into structured project briefs.

By combining requirement classification, clarification questions, editable brief generation, workspace organization, AI-assisted analysis, PostgreSQL integration, and a dedicated evaluation module, the platform aims to improve communication between clients and software development teams.

The project demonstrates the integration of frontend development, backend API engineering, database management, and AI-assisted requirement analysis into one application.

Its modular architecture also provides opportunities for future improvements, including advanced AI capabilities, complete authentication, deeper persistence integration, and production deployment.

## 13. Team Members

This project was developed collaboratively by the following team members:

1. **S.Rahul Bangar** – team lead
2. **S.Guru Poojitha** 
3. **Mahakala Spurthi** 
4. **S.Sarasij Reddy** 
5. **P.Sudeshna Reddy** 
6. **V.mokshagna**


#login credentials

   **login username-example@smtg.com**
   
   **pass-1234**
