from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import case, or_
from sqlalchemy.orm import Session, joinedload

from app.models import Account, Activity, Claim, StatusChange, User
from app.services.normalize import OPEN_STATUSES, VALID_STATUSES, days_until


def _hospital_name(db: Session, account_id: str) -> str:
    account = db.query(Account).filter(Account.account_id == account_id).first()
    return account.hospital_name if account else account_id


def serialize_claim_list_item(db: Session, claim: Claim, today: date | None = None) -> dict:
    today = today or date.today()
    return {
        "id": claim.id,
        "account_id": claim.account_id,
        "hospital_name": _hospital_name(db, claim.account_id),
        "claim_number": claim.claim_number,
        "patient_ref": claim.patient_ref,
        "payer_name": claim.payer_name,
        "status": claim.status,
        "denial_reason": claim.denial_reason,
        "expected_amount": claim.expected_amount,
        "total_paid": claim.total_paid,
        "balance_owed": claim.balance_owed,
        "appeal_deadline": claim.appeal_deadline,
        "days_to_deadline": days_until(claim.appeal_deadline, today) if claim.deadline_known else None,
        "deadline_known": claim.deadline_known,
        "next_follow_up": claim.next_follow_up,
        "date_of_service": claim.date_of_service,
    }


def get_work_queue(db: Session, today: date | None = None) -> list[dict]:
    today = today or date.today()
    # Unknown deadlines sort last among open claims; known soonest first; then balance.
    unknown_deadline_sort = case((Claim.deadline_known.is_(True), 0), else_=1)
    overdue_nulls = case((Claim.appeal_deadline.is_(None), 1), else_=0)
    claims = (
        db.query(Claim)
        .filter(Claim.status.in_(list(OPEN_STATUSES)))
        .order_by(
            unknown_deadline_sort.asc(),
            overdue_nulls.asc(),
            Claim.appeal_deadline.asc(),
            Claim.balance_owed.desc(),
        )
        .all()
    )
    return [serialize_claim_list_item(db, c, today) for c in claims]


def list_claims(
    db: Session,
    *,
    status: str | None = None,
    q: str | None = None,
    account_id: str | None = None,
) -> list[dict]:
    query = db.query(Claim)
    if status:
        query = query.filter(Claim.status == status)
    if account_id:
        query = query.filter(Claim.account_id == account_id)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Claim.claim_number.ilike(like),
                Claim.patient_ref.ilike(like),
                Claim.payer_name.ilike(like),
                Claim.denial_reason.ilike(like),
            )
        )
    claims = query.order_by(Claim.appeal_deadline.asc().nullslast(), Claim.balance_owed.desc()).all()
    return [serialize_claim_list_item(db, c) for c in claims]


def get_claim_detail(db: Session, claim_id: int) -> dict:
    claim = (
        db.query(Claim)
        .options(
            joinedload(Claim.payments),
            joinedload(Claim.activities),
            joinedload(Claim.status_changes).joinedload(StatusChange.user),
            joinedload(Claim.revisions),
        )
        .filter(Claim.id == claim_id)
        .first()
    )
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    base = serialize_claim_list_item(db, claim)
    base.update(
        {
            "billed_amount": claim.billed_amount,
            "denial_date": claim.denial_date,
            "denial_received_date": claim.denial_received_date,
            "source_created_at": claim.source_created_at,
            "payments": sorted(
                [
                    {
                        "id": p.id,
                        "payment_date": p.payment_date,
                        "amount": p.amount,
                        "reference": p.reference,
                        "matched": p.matched,
                        "import_note": p.import_note,
                    }
                    for p in claim.payments
                ],
                key=lambda p: p["payment_date"] or date.min,
                reverse=True,
            ),
            "activities": sorted(
                [
                    {
                        "id": a.id,
                        "activity_date": a.activity_date,
                        "type": a.type,
                        "author_name": a.author_name,
                        "note": a.note,
                        "previous_note": a.previous_note,
                        "corrected_at": a.corrected_at,
                        "correction_reason": a.correction_reason,
                    }
                    for a in claim.activities
                ],
                key=lambda a: a["activity_date"],
                reverse=True,
            ),
            "status_changes": sorted(
                [
                    {
                        "id": s.id,
                        "from_status": s.from_status,
                        "to_status": s.to_status,
                        "reason": s.reason,
                        "created_at": s.created_at,
                        "user": {
                            "id": s.user.id,
                            "username": s.user.username,
                            "full_name": s.user.full_name,
                        }
                        if s.user
                        else None,
                    }
                    for s in claim.status_changes
                ],
                key=lambda s: s["created_at"],
                reverse=True,
            ),
            "revisions": sorted(
                [
                    {
                        "id": r.id,
                        "claim_number_raw": r.claim_number_raw,
                        "expected_amount": r.expected_amount,
                        "status": r.status,
                        "source_created_at": r.source_created_at,
                        "superseded_at": r.superseded_at,
                    }
                    for r in claim.revisions
                ],
                key=lambda r: r["source_created_at"] or datetime.min,
                reverse=True,
            ),
        }
    )
    return base


def update_status(
    db: Session,
    claim_id: int,
    *,
    new_status: str,
    reason: str,
    user: User,
    next_follow_up: date | None = None,
) -> dict:
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    if new_status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Use one of: {sorted(VALID_STATUSES)}")
    if claim.status == "Denied - Final" and new_status != "Denied - Final" and not reason.strip():
        raise HTTPException(
            status_code=400,
            detail="A reason is required to reopen a claim after final denial",
        )
    if new_status == claim.status and next_follow_up is None:
        return get_claim_detail(db, claim_id)

    change = StatusChange(
        claim_id=claim.id,
        user_id=user.id,
        from_status=claim.status,
        to_status=new_status,
        reason=reason.strip(),
    )
    db.add(change)
    claim.status = new_status
    if next_follow_up is not None:
        claim.next_follow_up = next_follow_up
    db.commit()
    return get_claim_detail(db, claim_id)


def add_activity(
    db: Session,
    claim_id: int,
    *,
    activity_type: str,
    note: str,
    user: User,
    activity_date: datetime | None = None,
) -> dict:
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    activity = Activity(
        claim_id=claim.id,
        activity_date=activity_date or datetime.utcnow(),
        type=activity_type,
        author_name=user.full_name,
        user_id=user.id,
        note=note.strip(),
    )
    db.add(activity)
    db.commit()
    return get_claim_detail(db, claim_id)


def correct_activity(
    db: Session,
    claim_id: int,
    activity_id: int,
    *,
    note: str,
    correction_reason: str,
    user: User,
) -> dict:
    activity = (
        db.query(Activity)
        .filter(Activity.id == activity_id, Activity.claim_id == claim_id)
        .first()
    )
    if not activity:
        raise HTTPException(status_code=404, detail="Activity not found")
    activity.previous_note = activity.note
    activity.note = note.strip()
    activity.corrected_at = datetime.utcnow()
    activity.corrected_by_user_id = user.id
    activity.correction_reason = correction_reason.strip()
    db.commit()
    return get_claim_detail(db, claim_id)
