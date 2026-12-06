from __future__ import annotations

from decimal import Decimal

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.services.claims_service import get_claim_detail
from app.services.dashboard_service import get_dashboard


def _money(value: Decimal | float | int | str) -> str:
    return f"${Decimal(str(value)):,.2f}"


async def _chat(messages: list[dict[str, str]]) -> str | None:
    settings = get_settings()
    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.llm_model,
        "messages": messages,
        "temperature": 0.2,
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def _fallback_claim_summary(detail: dict) -> str:
    days = detail.get("days_to_deadline")
    deadline_bit = (
        "Appeal deadline is unknown because denial receipt date is missing."
        if not detail.get("deadline_known")
        else (
            f"Appeal deadline is {detail['appeal_deadline']} "
            f"({days} day{'s' if days != 1 else ''} remaining)."
            if days is not None and days >= 0
            else f"Appeal deadline {detail['appeal_deadline']} has passed ({abs(days)} days overdue)."
            if days is not None
            else "Appeal deadline is recorded without a day count."
        )
    )
    recent = detail.get("activities") or []
    latest = recent[0]["note"] if recent else "No analyst activity logged yet."
    paid = _money(detail["total_paid"])
    owed = _money(detail["balance_owed"])
    return (
        f"Claim {detail['claim_number']} for {detail['hospital_name']} "
        f"({detail['payer_name'] or 'unknown payer'}) is {detail['status']}. "
        f"Denial reason: {detail['denial_reason'] or 'not specified'}. "
        f"{deadline_bit} Expected recovery { _money(detail['expected_amount']) }; "
        f"{paid} received so far; {owed} still owed. "
        f"Latest note: {latest}"
    )


def _fallback_dashboard_narrative(dash: dict) -> str:
    top_hospital = dash["by_hospital"][0]["hospital"] if dash["by_hospital"] else "no hospitals yet"
    top_payer = dash["by_payer"][0]["payer"] if dash["by_payer"] else "no payers yet"
    overdue = int(dash["overdue_appeals"])
    due_soon = int(dash["due_soon"])
    overdue_bit = (
        f"{overdue} appeal is past the 180-day window"
        if overdue == 1
        else f"{overdue} appeals are past the 180-day window"
    )
    due_bit = "1 is due within two weeks" if due_soon == 1 else f"{due_soon} are due within two weeks"
    return (
        f"Recovered {_money(dash['recovered_this_month'])} this month and "
        f"{_money(dash['recovered_all_time'])} all time. "
        f"{dash['open_claims']} open claims still carry {_money(dash['open_balance'])}. "
        f"{overdue_bit} and {due_bit}. "
        f"Leading hospital recovery: {top_hospital}. Leading payer recovery: {top_payer}."
    )


async def summarize_claim(db: Session, claim_id: int) -> dict[str, str]:
    detail = get_claim_detail(db, claim_id)
    prompt = (
        "You are assisting hospital claims analysts. Write a concise 4-6 sentence summary "
        "of this claim's history for a busy analyst. Emphasize deadline risk, money still owed, "
        "and what the latest activities suggest. Do not invent facts.\n\n"
        f"CLAIM DATA:\n{detail}"
    )
    content = await _chat(
        [
            {"role": "system", "content": "You summarize ERISA claim workups accurately and briefly."},
            {"role": "user", "content": prompt},
        ]
    )
    if content:
        return {"summary": content, "source": "llm"}
    return {"summary": _fallback_claim_summary(detail), "source": "fallback"}


async def summarize_dashboard(db: Session) -> dict[str, str]:
    dash = get_dashboard(db)
    prompt = (
        "Write a short executive narrative (3-5 sentences) of recovery performance for "
        "claims analysts. Cover this month, open risk, and standout hospitals/payers. "
        "Do not invent numbers.\n\n"
        f"DASHBOARD DATA:\n{dash}"
    )
    content = await _chat(
        [
            {"role": "system", "content": "You write clear recovery dashboard narratives."},
            {"role": "user", "content": prompt},
        ]
    )
    if content:
        return {"summary": content, "source": "llm"}
    return {"summary": _fallback_dashboard_narrative(dash), "source": "fallback"}
