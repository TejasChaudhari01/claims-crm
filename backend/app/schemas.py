from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    full_name: str


class LoginRequest(BaseModel):
    username: str
    password: str


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    account_id: str
    hospital_name: str
    city: str
    state: str


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    payment_date: date | None
    amount: Decimal
    reference: str
    matched: bool
    import_note: str = ""


class ActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    activity_date: datetime
    type: str
    author_name: str
    note: str
    previous_note: str | None = None
    corrected_at: datetime | None = None
    correction_reason: str | None = None


class StatusChangeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    from_status: str
    to_status: str
    reason: str
    created_at: datetime
    user: UserOut | None = None


class ClaimRevisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    claim_number_raw: str
    expected_amount: Decimal
    status: str
    source_created_at: datetime | None
    superseded_at: datetime


class ClaimListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_id: str
    hospital_name: str = ""
    claim_number: str
    patient_ref: str
    payer_name: str
    status: str
    denial_reason: str
    expected_amount: Decimal
    total_paid: Decimal
    balance_owed: Decimal
    appeal_deadline: date | None
    days_to_deadline: int | None = None
    deadline_known: bool = True
    next_follow_up: date | None
    date_of_service: date | None


class ClaimDetail(ClaimListItem):
    billed_amount: Decimal
    denial_date: date | None
    denial_received_date: date | None
    source_created_at: datetime | None
    payments: list[PaymentOut] = []
    activities: list[ActivityOut] = []
    status_changes: list[StatusChangeOut] = []
    revisions: list[ClaimRevisionOut] = []


class ActivityCreate(BaseModel):
    type: str = Field(pattern="^(Call|Email|Chat|Note)$")
    note: str = Field(min_length=1)
    activity_date: datetime | None = None


class ActivityUpdate(BaseModel):
    note: str = Field(min_length=1)
    correction_reason: str = Field(min_length=1)


class StatusUpdate(BaseModel):
    status: str
    reason: str = ""
    next_follow_up: date | None = None


class ImportSummary(BaseModel):
    batch_id: int
    accounts_upserted: int
    claims_created: int
    claims_updated: int
    claims_skipped_older: int
    payments_created: int
    payments_duplicates: int
    payments_unmatched: int
    activities_created: int
    warnings: list[str]


class DashboardSummary(BaseModel):
    recovered_this_month: Decimal
    recovered_all_time: Decimal
    open_balance: Decimal
    open_claims: int
    overdue_appeals: int
    due_soon: int
    by_hospital: list[dict[str, Any]]
    by_payer: list[dict[str, Any]]
    monthly_trend: list[dict[str, Any]]


class AiSummaryResponse(BaseModel):
    summary: str
    source: str  # llm | fallback
