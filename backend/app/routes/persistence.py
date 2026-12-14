from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime, timezone

from app.database.db import get_db
from app.models.relational import User, ClientRequest, RequirementItem, Brief, BriefVersion, ChecklistItem, ClientQuestion
from briefready_ai.engine import analyze_request

router = APIRouter(prefix="/api/v1/workspace", tags=["Workspace persistence"])


class SaveAnalysisRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    request_text: str = Field(min_length=10, max_length=12000)


class ChecklistUpdate(BaseModel):
    is_completed: bool


class BriefUpdate(BaseModel):
    content: str = Field(min_length=1)


@router.post("/analyses")
def save_analysis(payload: SaveAnalysisRequest, db: Session = Depends(get_db)):
    # This is a lightweight workspace identity mapping, not authentication.
    # Secure user registration/login must be added before production use.
    user = db.query(User).filter(User.email == payload.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Workspace user not found. Register/login integration is required.")
    analysis = analyze_request(payload.request_text)
    try:
        request = ClientRequest(user_id=user.id, original_text=payload.request_text)
        db.add(request)
        db.flush()
        for bucket in ("confirmed", "unclear", "missing"):
            for item in analysis[bucket]:
                db.add(RequirementItem(
                    request_id=request.id,
                    requirement_text=item["text"],
                    classification=bucket,
                    supporting_quote=item.get("source_quote")
                ))
        brief_data = analysis["brief"]
        brief_content = "\n".join([
            brief_data["project_overview"], "",
            "DELIVERABLES", *[f"- {x}" for x in brief_data["deliverables"]], "",
            "SCOPE NOTES", *[f"- {x}" for x in brief_data["scope_notes"]], "",
            "UNRESOLVED FIELDS", *[f"- {x}" for x in brief_data["unresolved_fields"]], "",
            f"Definition of done: {brief_data['definition_of_done']}"
        ])
        brief = Brief(request_id=request.id, title="Project brief", content=brief_content)
        db.add(brief)
        db.flush()
        db.add(BriefVersion(brief_id=brief.id, version_number=1, content=brief_content))
        for item in analysis["checklist"]:
            db.add(ChecklistItem(request_id=request.id, item_text=item["item"]))
        for item in analysis["questions"]:
            db.add(ClientQuestion(request_id=request.id, question_text=item["question"], priority=item["priority"]))
        db.commit()
        return {"request_id": request.id, "brief_id": brief.id, "message": "Analysis and related records saved."}
    except Exception:
        db.rollback()
        raise


@router.get("/analyses")
def list_analyses(email: EmailStr, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return {"analyses": []}
    requests = db.query(ClientRequest).filter(ClientRequest.user_id == user.id).order_by(desc(ClientRequest.created_at)).all()
    result = []
    for req in requests:
        brief = db.query(Brief).filter(Brief.request_id == req.id).order_by(desc(Brief.created_at)).first()
        result.append({
            "request_id": req.id,
            "original_text": req.original_text,
            "created_at": req.created_at,
            "brief": {"id": brief.id, "title": brief.title, "content": brief.content, "status": brief.status} if brief else None,
            "requirements": [{"text": x.requirement_text, "classification": x.classification, "quote": x.supporting_quote} for x in db.query(RequirementItem).filter(RequirementItem.request_id == req.id).all()],
            "checklist": [{"id": x.id, "item": x.item_text, "is_completed": x.is_completed} for x in db.query(ChecklistItem).filter(ChecklistItem.request_id == req.id).all()],
            "questions": [{"id": x.id, "question": x.question_text, "priority": x.priority, "is_answered": x.is_answered} for x in db.query(ClientQuestion).filter(ClientQuestion.request_id == req.id).all()]
        })
    return {"analyses": result}


@router.patch("/checklist/{item_id}")
def update_checklist(item_id: int, payload: ChecklistUpdate, db: Session = Depends(get_db)):
    item = db.query(ChecklistItem).filter(ChecklistItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Checklist item not found")
    item.is_completed = payload.is_completed
    db.commit()
    return {"id": item.id, "is_completed": item.is_completed}


@router.put("/briefs/{brief_id}")
def update_brief(brief_id: int, payload: BriefUpdate, db: Session = Depends(get_db)):
    brief = db.query(Brief).filter(Brief.id == brief_id).first()
    if not brief:
        raise HTTPException(status_code=404, detail="Brief not found")
    latest = db.query(BriefVersion).filter(BriefVersion.brief_id == brief.id).order_by(desc(BriefVersion.version_number)).first()
    version = (latest.version_number if latest else 0) + 1
    brief.content = payload.content
    brief.updated_at = datetime.now(timezone.utc)
    db.add(BriefVersion(brief_id=brief.id, version_number=version, content=payload.content))
    db.commit()
    return {"brief_id": brief.id, "version_number": version, "message": "Brief updated and version saved"}
