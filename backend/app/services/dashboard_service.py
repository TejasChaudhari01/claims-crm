from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import extract, func
from sqlalchemy.orm import Session

from app.models import Account, Claim, Payment
from app.services.normalize import OPEN_STATUSES


def get_dashboard(db: Session, today: date | None = None) -> dict:
    today = today or date.today()
    month_start = today.replace(day=1)

    recovered_all = db.query(func.coalesce(func.sum(Payment.amount), 0)).filter(Payment.matched.is_(True)).scalar()
    recovered_month = (
        db.query(func.coalesce(func.sum(Payment.amount), 0))
        .filter(Payment.matched.is_(True), Payment.payment_date >= month_start)
        .scalar()
    )
    open_balance = (
        db.query(func.coalesce(func.sum(Claim.balance_owed), 0))
        .filter(Claim.status.in_(list(OPEN_STATUSES)))
        .scalar()
    )
    open_claims = db.query(func.count(Claim.id)).filter(Claim.status.in_(list(OPEN_STATUSES))).scalar()
    overdue = (
        db.query(func.count(Claim.id))
        .filter(
            Claim.status.in_(list(OPEN_STATUSES)),
            Claim.deadline_known.is_(True),
            Claim.appeal_deadline < today,
        )
        .scalar()
    )
    due_soon = (
        db.query(func.count(Claim.id))
        .filter(
            Claim.status.in_(list(OPEN_STATUSES)),
            Claim.deadline_known.is_(True),
            Claim.appeal_deadline >= today,
            Claim.appeal_deadline <= date.fromordinal(today.toordinal() + 14),
        )
        .scalar()
    )

    by_hospital_rows = (
        db.query(
            Account.hospital_name,
            func.coalesce(func.sum(Payment.amount), 0).label("recovered"),
        )
        .join(Claim, Claim.account_id == Account.account_id)
        .join(Payment, Payment.claim_id == Claim.id)
        .filter(Payment.matched.is_(True))
        .group_by(Account.hospital_name)
        .order_by(func.sum(Payment.amount).desc())
        .all()
    )

    payer_label = func.coalesce(func.nullif(Claim.payer_name, ""), "Unknown")
    by_payer_rows = (
        db.query(
            payer_label.label("payer"),
            func.coalesce(func.sum(Payment.amount), 0).label("recovered"),
        )
        .join(Payment, Payment.claim_id == Claim.id)
        .filter(Payment.matched.is_(True))
        .group_by(payer_label)
        .order_by(func.sum(Payment.amount).desc())
        .all()
    )

    trend_rows = (
        db.query(
            extract("year", Payment.payment_date).label("year"),
            extract("month", Payment.payment_date).label("month"),
            func.coalesce(func.sum(Payment.amount), 0).label("recovered"),
        )
        .filter(Payment.matched.is_(True), Payment.payment_date.isnot(None))
        .group_by("year", "month")
        .order_by("year", "month")
        .all()
    )

    return {
        "recovered_this_month": Decimal(str(recovered_month)),
        "recovered_all_time": Decimal(str(recovered_all)),
        "open_balance": Decimal(str(open_balance)),
        "open_claims": int(open_claims or 0),
        "overdue_appeals": int(overdue or 0),
        "due_soon": int(due_soon or 0),
        "by_hospital": [
            {"hospital": name, "recovered": Decimal(str(amount))} for name, amount in by_hospital_rows
        ],
        "by_payer": [
            {"payer": name, "recovered": Decimal(str(amount))} for name, amount in by_payer_rows
        ],
        "monthly_trend": [
            {
                "month": f"{int(year):04d}-{int(month):02d}",
                "recovered": Decimal(str(amount)),
            }
            for year, month, amount in trend_rows
        ],
    }
