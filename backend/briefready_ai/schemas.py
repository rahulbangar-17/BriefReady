from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class AnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_text: str = Field(min_length=10, max_length=12000)


class EvidenceItem(BaseModel):
    text: str
    status: Literal["confirmed", "unclear", "missing"]
    source_quote: str | None = None
    reason: str


class ChecklistItem(BaseModel):
    item: str
    status: Literal["pending", "to_be_confirmed"] = "pending"
    source_quote: str | None = None


class ClientQuestion(BaseModel):
    priority: Literal["high", "medium", "low"]
    question: str
    relates_to: str


class EditableBrief(BaseModel):
    project_overview: str
    deliverables: list[str]
    scope_notes: list[str]
    unresolved_fields: list[str]
    definition_of_done: str


class AnalysisResponse(BaseModel):
    original_request: str
    confirmed: list[EvidenceItem]
    unclear: list[EvidenceItem]
    missing: list[EvidenceItem]
    brief: EditableBrief
    checklist: list[ChecklistItem]
    questions: list[ClientQuestion]
    confidence_note: str
