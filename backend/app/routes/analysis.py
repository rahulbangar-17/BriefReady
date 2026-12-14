import json

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.services.classifier import classify_requirements
from app.services.extractor import extract_project_details
from app.services.brief_generator import generate_project_brief
from app.services.question_generator import generate_clarification_questions
from app.services.deliverables import generate_deliverables
from app.services.pdf_generator import generate_pdf

from app.database.db import get_db
from app.models.project import Project

router = APIRouter()


class AnalysisRequest(BaseModel):
    client_request: str

class ProjectUpdateRequest(BaseModel):
    client_request: str


# 1. Requirement Analysis
@router.post("/analysis")
def analyze_request(data: AnalysisRequest):
    analysis_result = classify_requirements(data.client_request)
    project_details = extract_project_details(data.client_request)

    return {
        "message": "Analysis completed successfully",
        "analysis": analysis_result,
        "project_details": project_details
    }


# 2. Structured Project Brief
@router.post("/brief/generate")
def generate_brief(data: AnalysisRequest):
    brief = generate_project_brief(data.client_request)

    return {
        "message": "Project brief generated successfully",
        "brief": brief
    }


# 3. Clarification Questions
@router.post("/questions/generate")
def generate_questions(data: AnalysisRequest):
    questions = generate_clarification_questions(data.client_request)

    return {
        "message": "Clarification questions generated successfully",
        "result": questions
    }


# 4. Deliverables Checklist
@router.post("/deliverables/generate")
def create_deliverables(data: AnalysisRequest):
    result = generate_deliverables(data.client_request)

    return {
        "message": "Deliverables checklist generated successfully",
        "result": result
    }


# 5. PDF Generation
@router.post("/pdf/generate")
def create_pdf(data: AnalysisRequest):
    brief = generate_project_brief(data.client_request)
    deliverables = generate_deliverables(data.client_request)

    file_path = generate_pdf(brief, deliverables)

    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename="BriefReady_Project_Brief.pdf"
    )


# 6. Persist the complete AI analysis and editable workspace state.
from briefready_ai.engine import analyze_request


class SaveProjectRequest(BaseModel):
    client_request: str
    analysis_result: dict | None = None
    checked: list[bool] = []


class UpdateProjectRequest(BaseModel):
    analysis_result: dict
    checked: list[bool] = []


def _project_payload(project):
    try:
        brief = json.loads(project.project_brief)
    except (TypeError, json.JSONDecodeError):
        brief = project.project_brief
    try:
        deliverables = json.loads(project.deliverables)
    except (TypeError, json.JSONDecodeError):
        deliverables = []
    try:
        analysis = json.loads(project.analysis_result) if project.analysis_result else None
    except (TypeError, json.JSONDecodeError):
        analysis = None
    return {
        "id": project.id, "project_title": project.project_title,
        "client_request": project.client_request, "project_brief": brief,
        "deliverables": deliverables, "analysis_result": analysis,
        "created_at": project.created_at,
    }


@router.post("/projects/save")
def save_project(data: SaveProjectRequest, db: Session = Depends(get_db)):
    if not data.client_request.strip():
        raise HTTPException(status_code=422, detail="Client request cannot be empty.")
    analysis = data.analysis_result or analyze_request(data.client_request)
    brief_data = analysis.get("brief", {})
    brief_text = brief_data if isinstance(brief_data, str) else json.dumps(brief_data, ensure_ascii=False)
    checklist = analysis.get("checklist", [])
    checklist_text = json.dumps(checklist, ensure_ascii=False)
    analysis["checked"] = data.checked or [False] * len(checklist)
    title = (brief_data.get("project_overview") if isinstance(brief_data, dict) else str(brief_data).splitlines()[0] if brief_data else "") or "Untitled project"
    new_project = Project(
        project_title=title[:200], client_request=data.client_request.strip(),
        project_brief=brief_text, deliverables=checklist_text,
        analysis_result=json.dumps(analysis, ensure_ascii=False),
    )
    try:
        db.add(new_project)
        db.commit()
        db.refresh(new_project)
        return {"message": "Project and analysis saved.", "project_id": new_project.id,
                "project_title": new_project.project_title}
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not save project to the database.")


@router.get("/projects")
def get_all_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.created_at.desc()).all()
    return {"total_projects": len(projects), "projects": [_project_payload(p) for p in projects]}


@router.get("/projects/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == project_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Project not found")
    return _project_payload(item)


@router.put("/projects/{project_id}")
def update_project(project_id: int, data: UpdateProjectRequest, db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == project_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Project not found")
    analysis = data.analysis_result
    analysis["checked"] = data.checked
    brief = analysis.get("brief", "")
    item.project_brief = brief if isinstance(brief, str) else json.dumps(brief, ensure_ascii=False)
    item.deliverables = json.dumps(analysis.get("checklist", []), ensure_ascii=False)
    item.analysis_result = json.dumps(analysis, ensure_ascii=False)
    db.commit()
    return {"project_id": item.id, "message": "Project updated."}


@router.delete("/projects/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == project_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(item)
    db.commit()
    return {"message": "Project deleted."}
