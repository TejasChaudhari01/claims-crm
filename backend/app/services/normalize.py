"""Parsing and normalization helpers for messy hospital CSV exports."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

SENTINEL_DATES = {
    date(1900, 1, 1),
    date(1899, 12, 31),
    date(1999, 1, 1),
    date(1, 1, 1),
}

STATUS_ALIASES = {
    "new": "New",
    "in review": "In Review",
    "in-review": "In Review",
    "appealed": "Appealed",
    "paid": "Paid",
    "denied - final": "Denied - Final",
    "denied-final": "Denied - Final",
    "final denial": "Denied - Final",
    "denied": "Denied - Final",
}

OPEN_STATUSES = {"New", "In Review", "Appealed"}
CLOSED_STATUSES = {"Paid", "Denied - Final"}
VALID_STATUSES = OPEN_STATUSES | CLOSED_STATUSES
ACTIVITY_TYPES = {"Call", "Email", "Chat", "Note"}


def normalize_claim_number(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    # Keep trailing letter suffixes (e.g. 437517A) while stripping zero-padding.
    match = re.fullmatch(r"0*([0-9]+[A-Za-z]?)", raw)
    if match:
        return match.group(1).upper()
    return raw.lstrip("0") or "0"


def normalize_payer_name(value: Any) -> str:
    raw = " ".join(str(value or "").split())
    if not raw:
        return ""
    return raw.title()


def normalize_reference(value: Any) -> str:
    return str(value or "").strip().upper()


def parse_money(value: Any) -> Decimal:
    if value is None:
        return Decimal("0.00")
    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value)).quantize(Decimal("0.01"))
    text = str(value).strip()
    if not text:
        return Decimal("0.00")
    negative = text.startswith("(") and text.endswith(")")
    text = text.replace("$", "").replace(",", "").replace("(", "").replace(")", "").strip()
    try:
        amount = Decimal(text).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Unrecognized money value: {value!r}") from None
    return -amount if negative else amount


def parse_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    for fmt in (
        "%Y-%m-%d",
        "%m/%d/%Y",
        "%m/%d/%y",
        "%Y/%m/%d",
        "%d-%b-%Y",
        "%Y-%m-%dT%H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
    ):
        try:
            parsed = datetime.strptime(text, fmt).date()
            if parsed in SENTINEL_DATES:
                return None
            return parsed
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date value: {value!r}")


def parse_datetime(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).strip()
    if not text:
        return None
    for fmt in (
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%m/%d/%Y",
    ):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    # Date-only fallback
    d = parse_date(text)
    return datetime(d.year, d.month, d.day) if d else None


def normalize_status(value: Any) -> str:
    raw = " ".join(str(value or "").split())
    if not raw:
        return "New"
    return STATUS_ALIASES.get(raw.lower(), raw)


def compute_appeal_deadline(denial_received: date | None) -> date | None:
    if denial_received is None:
        return None
    return denial_received + timedelta(days=180)


def days_until(deadline: date | None, today: date | None = None) -> int | None:
    if deadline is None:
        return None
    today = today or date.today()
    return (deadline - today).days
