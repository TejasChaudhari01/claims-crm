from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import AiSummaryResponse
from app.services import ai_service

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/claims/{claim_id}/summary", response_model=AiSummaryResponse)
async def claim_summary(
    claim_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await ai_service.summarize_claim(db, claim_id)


@router.post("/dashboard/narrative", response_model=AiSummaryResponse)
async def dashboard_narrative(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return await ai_service.summarize_dashboard(db)
