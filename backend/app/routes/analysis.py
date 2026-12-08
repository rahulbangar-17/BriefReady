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


# 6. Save Project to Database
@router.post("/projects/save")
def save_project(
    data: AnalysisRequest,
    db: Session = Depends(get_db)
):
    brief = generate_project_brief(data.client_request)
    deliverables = generate_deliverables(data.client_request)

    new_project = Project(
        project_title=brief["project_title"],
        client_request=data.client_request,
        project_brief=json.dumps(brief, ensure_ascii=False),
        deliverables=json.dumps(deliverables, ensure_ascii=False)
    )

    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    return {
        "message": "Project saved successfully",
        "project_id": new_project.id,
        "project_title": new_project.project_title
    }
# 7. Retrieve All Saved Projects
@router.get("/projects")
def get_all_projects(db: Session = Depends(get_db)):

    projects = db.query(Project).order_by(
        Project.created_at.desc()
    ).all()

    result = []

    for project in projects:
        result.append({
            "id": project.id,
            "project_title": project.project_title,
            "client_request": project.client_request,
            "project_brief": json.loads(project.project_brief),
            "deliverables": json.loads(project.deliverables),
            "created_at": project.created_at
        })

    return {
        "total_projects": len(result),
        "projects": result
    }
# 8. Retrieve Individual Project
@router.get("/projects/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db)):

    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if not project:
        return {
            "message": "Project not found"
        }

    return {
        "id": project.id,
        "project_title": project.project_title,
        "client_request": project.client_request,
        "project_brief": json.loads(project.project_brief),
        "deliverables": json.loads(project.deliverables),
        "created_at": project.created_at
    }
# 9. Delete Saved Project
@router.delete("/projects/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db)
):

    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    db.delete(project)
    db.commit()

    return {
        "message": "Project deleted successfully",
        "project_id": project_id
    }

# 10. Update Saved Project
@router.put("/projects/{project_id}")
def update_project(
    project_id: int,
    data: ProjectUpdateRequest,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    brief = generate_project_brief(data.client_request)
    deliverables = generate_deliverables(data.client_request)

    project.project_title = brief["project_title"]
    project.client_request = data.client_request
    project.project_brief = json.dumps(
        brief, ensure_ascii=False
    )
    project.deliverables = json.dumps(
        deliverables, ensure_ascii=False
    )

    db.commit()
    db.refresh(project)

    return {
        "message": "Project updated successfully",
        "project_id": project.id,
        "project_title": project.project_title
    }