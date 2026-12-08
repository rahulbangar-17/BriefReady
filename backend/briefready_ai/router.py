"""Optional FastAPI adapter. Include this router in the main backend."""
from fastapi import APIRouter, HTTPException
from pydantic import ValidationError
from .schemas import AnalysisRequest, AnalysisResponse
from .engine import analyze_request

router = APIRouter(prefix="/api/v1/ai", tags=["BriefReady AI"])


@router.post("/analyze", response_model=AnalysisResponse)
def analyze(payload: AnalysisRequest):
    try:
        return analyze_request(payload.request_text)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    except Exception as exc:
        # Avoid leaking internals or client text in error responses.
        raise HTTPException(status_code=500, detail="AI analysis failed. Please try again.") from exc
