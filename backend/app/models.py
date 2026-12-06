from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(128))
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    activities: Mapped[list[Activity]] = relationship(
        back_populates="user",
        foreign_keys="Activity.user_id",
    )
    status_changes: Mapped[list[StatusChange]] = relationship(back_populates="user")


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    hospital_name: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(128), default="")
    state: Mapped[str] = mapped_column(String(32), default="")

    claims: Mapped[list[Claim]] = relationship(back_populates="account")


class Claim(Base):
    __tablename__ = "claims"
    __table_args__ = (
        UniqueConstraint("account_id", "claim_number_norm", name="uq_claim_identity"),
        Index("ix_claims_work_queue", "status", "appeal_deadline", "balance_owed"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[str] = mapped_column(String(32), ForeignKey("accounts.account_id"), index=True)
    claim_number: Mapped[str] = mapped_column(String(64))
    claim_number_norm: Mapped[str] = mapped_column(String(64), index=True)
    patient_ref: Mapped[str] = mapped_column(String(64), default="")
    payer_name: Mapped[str] = mapped_column(String(255), default="")
    payer_name_norm: Mapped[str] = mapped_column(String(255), default="", index=True)
    date_of_service: Mapped[date | None] = mapped_column(Date, nullable=True)
    billed_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    expected_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    denial_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    denial_received_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    denial_reason: Mapped[str] = mapped_column(String(255), default="")
    status: Mapped[str] = mapped_column(String(64), default="New", index=True)
    next_follow_up: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    appeal_deadline: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    total_paid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    balance_owed: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    deadline_known: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    account: Mapped[Account] = relationship(back_populates="claims")
    revisions: Mapped[list[ClaimRevision]] = relationship(back_populates="claim", cascade="all, delete-orphan")
    payments: Mapped[list[Payment]] = relationship(back_populates="claim")
    activities: Mapped[list[Activity]] = relationship(back_populates="claim")
    status_changes: Mapped[list[StatusChange]] = relationship(back_populates="claim")


class ClaimRevision(Base):
    """Prior hospital-file versions of a claim kept for audit."""

    __tablename__ = "claim_revisions"

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"), index=True)
    claim_number_raw: Mapped[str] = mapped_column(String(64))
    patient_ref: Mapped[str] = mapped_column(String(64), default="")
    payer_name: Mapped[str] = mapped_column(String(255), default="")
    date_of_service: Mapped[date | None] = mapped_column(Date, nullable=True)
    billed_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    expected_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    denial_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    denial_received_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    denial_reason: Mapped[str] = mapped_column(String(255), default="")
    status: Mapped[str] = mapped_column(String(64), default="")
    next_follow_up: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_created_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    superseded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    claim: Mapped[Claim] = relationship(back_populates="revisions")


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (UniqueConstraint("reference_norm", name="uq_payment_reference"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int | None] = mapped_column(ForeignKey("claims.id"), nullable=True, index=True)
    account_id: Mapped[str] = mapped_column(String(32), index=True)
    claim_number_raw: Mapped[str] = mapped_column(String(64))
    claim_number_norm: Mapped[str] = mapped_column(String(64), index=True)
    payment_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    reference: Mapped[str] = mapped_column(String(128))
    reference_norm: Mapped[str] = mapped_column(String(128))
    matched: Mapped[bool] = mapped_column(Boolean, default=True)
    import_note: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    claim: Mapped[Claim | None] = relationship(back_populates="payments")


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"), index=True)
    activity_date: Mapped[datetime] = mapped_column(DateTime, index=True)
    type: Mapped[str] = mapped_column(String(32))  # Call, Email, Chat, Note
    author_name: Mapped[str] = mapped_column(String(128), default="")
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")
    previous_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    corrected_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    correction_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    claim: Mapped[Claim] = relationship(back_populates="activities")
    user: Mapped[User | None] = relationship(
        back_populates="activities",
        foreign_keys=[user_id],
    )


class StatusChange(Base):
    __tablename__ = "status_changes"

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    from_status: Mapped[str] = mapped_column(String(64))
    to_status: Mapped[str] = mapped_column(String(64))
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    claim: Mapped[Claim] = relationship(back_populates="status_changes")
    user: Mapped[User] = relationship(back_populates="status_changes")


class ImportBatch(Base):
    __tablename__ = "import_batches"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    source_label: Mapped[str] = mapped_column(String(255), default="upload")
    accounts_upserted: Mapped[int] = mapped_column(default=0)
    claims_created: Mapped[int] = mapped_column(default=0)
    claims_updated: Mapped[int] = mapped_column(default=0)
    claims_skipped_older: Mapped[int] = mapped_column(default=0)
    payments_created: Mapped[int] = mapped_column(default=0)
    payments_duplicates: Mapped[int] = mapped_column(default=0)
    payments_unmatched: Mapped[int] = mapped_column(default=0)
    activities_created: Mapped[int] = mapped_column(default=0)
    warnings_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
