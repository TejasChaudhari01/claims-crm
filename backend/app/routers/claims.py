from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import (
    ActivityCreate,
    ActivityUpdate,
    ClaimDetail,
    ClaimListItem,
    StatusUpdate,
)
from app.services import claims_service

router = APIRouter(prefix="/api/claims", tags=["claims"])


@router.get("/work-queue", response_model=list[ClaimListItem])
def work_queue(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return claims_service.get_work_queue(db)


@router.get("", response_model=list[ClaimListItem])
def list_claims(
    status: str | None = None,
    q: str | None = Query(default=None),
    account_id: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return claims_service.list_claims(db, status=status, q=q, account_id=account_id)


@router.get("/{claim_id}", response_model=ClaimDetail)
def get_claim(
    claim_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return claims_service.get_claim_detail(db, claim_id)


@router.post("/{claim_id}/status", response_model=ClaimDetail)
def change_status(
    claim_id: int,
    body: StatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return claims_service.update_status(
        db,
        claim_id,
        new_status=body.status,
        reason=body.reason,
        user=current_user,
        next_follow_up=body.next_follow_up,
    )


@router.post("/{claim_id}/activities", response_model=ClaimDetail)
def create_activity(
    claim_id: int,
    body: ActivityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return claims_service.add_activity(
        db,
        claim_id,
        activity_type=body.type,
        note=body.note,
        user=current_user,
        activity_date=body.activity_date,
    )


@router.patch("/{claim_id}/activities/{activity_id}", response_model=ClaimDetail)
def edit_activity(
    claim_id: int,
    activity_id: int,
    body: ActivityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return claims_service.correct_activity(
        db,
        claim_id,
        activity_id,
        note=body.note,
        correction_reason=body.correction_reason,
        user=current_user,
    )
