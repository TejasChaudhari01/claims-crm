from __future__ import annotations

import csv
import io
import json
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.models import (
    Account,
    Activity,
    Claim,
    ClaimRevision,
    ImportBatch,
    Payment,
    User,
)
from app.services.normalize import (
    compute_appeal_deadline,
    normalize_claim_number,
    normalize_payer_name,
    normalize_reference,
    normalize_status,
    parse_date,
    parse_datetime,
    parse_money,
)


def _read_csv(content: bytes | str) -> list[dict[str, str]]:
    if isinstance(content, bytes):
        text = content.decode("utf-8-sig")
    else:
        text = content
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV has no header row")
    rows: list[dict[str, str]] = []
    for row in reader:
        rows.append({(k or "").strip(): (v or "").strip() if v is not None else "" for k, v in row.items()})
    return rows


def _recalc_claim_money(db: Session, claim: Claim) -> None:
    total = (
        db.query(Payment)
        .filter(Payment.claim_id == claim.id, Payment.matched.is_(True))
        .with_entities(Payment.amount)
        .all()
    )
    paid = sum((row[0] for row in total), Decimal("0.00"))
    claim.total_paid = paid
    claim.balance_owed = max(claim.expected_amount - paid, Decimal("0.00"))


def _snapshot_revision(claim: Claim) -> ClaimRevision:
    return ClaimRevision(
        claim_id=claim.id,
        claim_number_raw=claim.claim_number,
        patient_ref=claim.patient_ref,
        payer_name=claim.payer_name,
        date_of_service=claim.date_of_service,
        billed_amount=claim.billed_amount,
        expected_amount=claim.expected_amount,
        denial_date=claim.denial_date,
        denial_received_date=claim.denial_received_date,
        denial_reason=claim.denial_reason,
        status=claim.status,
        next_follow_up=claim.next_follow_up,
        source_created_at=claim.source_created_at,
    )


def import_files(
    db: Session,
    *,
    accounts_csv: bytes | str | None = None,
    claims_csv: bytes | str | None = None,
    payments_csv: bytes | str | None = None,
    activities_csv: bytes | str | None = None,
    user: User | None = None,
    source_label: str = "upload",
) -> ImportBatch:
    warnings: list[str] = []
    batch = ImportBatch(user_id=user.id if user else None, source_label=source_label)
    db.add(batch)
    db.flush()

    if accounts_csv is not None:
        for row in _read_csv(accounts_csv):
            account_id = row.get("account_id", "").strip()
            if not account_id:
                warnings.append("Skipped account row with empty account_id")
                continue
            account = db.query(Account).filter(Account.account_id == account_id).first()
            if account:
                account.hospital_name = row.get("hospital_name", account.hospital_name)
                account.city = row.get("city", account.city)
                account.state = row.get("state", account.state)
            else:
                db.add(
                    Account(
                        account_id=account_id,
                        hospital_name=row.get("hospital_name", account_id),
                        city=row.get("city", ""),
                        state=row.get("state", ""),
                    )
                )
            batch.accounts_upserted += 1
        db.flush()

    claim_index: dict[tuple[str, str], Claim] = {
        (c.account_id, c.claim_number_norm): c for c in db.query(Claim).all()
    }

    if claims_csv is not None:
        # Process oldest first so the newest version wins cleanly when writing.
        claim_rows: list[dict[str, Any]] = []
        for row in _read_csv(claims_csv):
            try:
                source_created = parse_datetime(row.get("created_at"))
            except ValueError as exc:
                warnings.append(f"Claim {row.get('claim_number')}: {exc}")
                source_created = None
            claim_rows.append({**row, "_source_created": source_created})
        claim_rows.sort(key=lambda r: r["_source_created"] or datetime.min)

        for row in claim_rows:
            account_id = row.get("account_id", "").strip()
            raw_number = row.get("claim_number", "")
            norm = normalize_claim_number(raw_number)
            if not account_id or not norm:
                warnings.append(f"Skipped claim with missing identity: {row}")
                continue

            if not db.query(Account).filter(Account.account_id == account_id).first():
                db.add(Account(account_id=account_id, hospital_name=f"Unknown ({account_id})"))
                db.flush()
                warnings.append(f"Created placeholder account {account_id} from claims file")

            try:
                billed = parse_money(row.get("billed_amount"))
                expected = parse_money(row.get("expected_amount"))
            except ValueError as exc:
                warnings.append(f"Claim {raw_number}: {exc}")
                continue

            try:
                dos = parse_date(row.get("date_of_service"))
                denial_date = parse_date(row.get("denial_date"))
                denial_received = parse_date(row.get("denial_received_date"))
                next_follow_up = parse_date(row.get("next_follow_up"))
            except ValueError as exc:
                warnings.append(f"Claim {raw_number}: {exc}")
                continue

            if not denial_received:
                warnings.append(
                    f"Claim {account_id}/{norm}: missing or sentinel denial_received_date; "
                    "appeal deadline unknown"
                )

            payer = normalize_payer_name(row.get("payer_name"))
            if not payer:
                warnings.append(f"Claim {account_id}/{norm}: blank payer name")

            status = normalize_status(row.get("status"))
            source_created = row["_source_created"]
            key = (account_id, norm)
            existing = claim_index.get(key)

            if existing is None:
                claim = Claim(
                    account_id=account_id,
                    claim_number=norm,
                    claim_number_norm=norm,
                    patient_ref=row.get("patient_ref", ""),
                    payer_name=payer,
                    payer_name_norm=payer,
                    date_of_service=dos,
                    billed_amount=billed,
                    expected_amount=expected,
                    denial_date=denial_date,
                    denial_received_date=denial_received,
                    denial_reason=row.get("denial_reason", ""),
                    status=status,
                    next_follow_up=next_follow_up,
                    source_created_at=source_created,
                    appeal_deadline=compute_appeal_deadline(denial_received),
                    deadline_known=denial_received is not None,
                    balance_owed=expected,
                )
                db.add(claim)
                db.flush()
                claim_index[key] = claim
                batch.claims_created += 1
            else:
                existing_created = existing.source_created_at or datetime.min
                incoming_created = source_created or datetime.min
                if incoming_created < existing_created:
                    # Older file version — keep for history but do not overwrite current.
                    db.add(
                        ClaimRevision(
                            claim_id=existing.id,
                            claim_number_raw=str(raw_number),
                            patient_ref=row.get("patient_ref", ""),
                            payer_name=payer,
                            date_of_service=dos,
                            billed_amount=billed,
                            expected_amount=expected,
                            denial_date=denial_date,
                            denial_received_date=denial_received,
                            denial_reason=row.get("denial_reason", ""),
                            status=status,
                            next_follow_up=next_follow_up,
                            source_created_at=source_created,
                        )
                    )
                    batch.claims_skipped_older += 1
                    continue

                if incoming_created > existing_created or (
                    incoming_created == existing_created
                    and (
                        expected != existing.expected_amount
                        or status != existing.status
                        or str(raw_number).strip() != existing.claim_number
                    )
                ):
                    db.add(_snapshot_revision(existing))
                    existing.claim_number = norm
                    existing.patient_ref = row.get("patient_ref", existing.patient_ref)
                    existing.payer_name = payer or existing.payer_name
                    existing.payer_name_norm = payer or existing.payer_name_norm
                    existing.date_of_service = dos or existing.date_of_service
                    existing.billed_amount = billed
                    existing.expected_amount = expected
                    existing.denial_date = denial_date or existing.denial_date
                    existing.denial_received_date = denial_received
                    existing.denial_reason = row.get("denial_reason", existing.denial_reason)
                    # Analyst-driven statuses (Paid / Denied - Final / In Review) win over
                    # stale hospital file statuses unless the incoming file is clearly newer
                    # and marks Paid with matching dollars — still prefer hospital status on
                    # fresh versions so weekly files can close loops.
                    existing.status = status
                    existing.next_follow_up = next_follow_up
                    existing.source_created_at = source_created
                    existing.appeal_deadline = compute_appeal_deadline(denial_received)
                    existing.deadline_known = denial_received is not None
                    _recalc_claim_money(db, existing)
                    batch.claims_updated += 1
                else:
                    batch.claims_skipped_older += 1
        db.flush()

    # Refresh index after claims import
    claim_index = {(c.account_id, c.claim_number_norm): c for c in db.query(Claim).all()}

    if payments_csv is not None:
        for row in _read_csv(payments_csv):
            account_id = row.get("account_id", "").strip()
            raw_number = row.get("claim_number", "")
            norm = normalize_claim_number(raw_number)
            ref_raw = row.get("reference", "")
            ref_norm = normalize_reference(ref_raw)
            if not ref_norm:
                warnings.append(f"Skipped payment without reference for claim {raw_number}")
                continue

            existing_payment = db.query(Payment).filter(Payment.reference_norm == ref_norm).first()
            if existing_payment:
                batch.payments_duplicates += 1
                continue

            try:
                amount = parse_money(row.get("amount"))
                payment_date = parse_date(row.get("payment_date"))
            except ValueError as exc:
                warnings.append(f"Payment {ref_raw}: {exc}")
                continue

            claim = claim_index.get((account_id, norm))
            matched = claim is not None
            note = ""
            if not matched:
                # Try same claim number on any account (wrong-account payment)
                alternates = [c for (acc, n), c in claim_index.items() if n == norm]
                if len(alternates) == 1:
                    claim = alternates[0]
                    matched = True
                    note = f"Matched by claim number only; file account was {account_id}"
                    warnings.append(
                        f"Payment {ref_norm}: account {account_id} did not match claim; "
                        f"attached to {claim.account_id}/{claim.claim_number_norm}"
                    )
                elif alternates:
                    warnings.append(
                        f"Payment {ref_norm}: claim {norm} exists on multiple accounts; left unmatched"
                    )
                    note = "Ambiguous claim match"
                else:
                    warnings.append(f"Payment {ref_norm}: no claim found for {account_id}/{norm}")
                    note = "Unmatched payment"
                    batch.payments_unmatched += 1

            payment = Payment(
                claim_id=claim.id if claim else None,
                account_id=account_id,
                claim_number_raw=str(raw_number),
                claim_number_norm=norm,
                payment_date=payment_date,
                amount=amount,
                reference=ref_raw.strip() or ref_norm,
                reference_norm=ref_norm,
                matched=matched,
                import_note=note,
            )
            db.add(payment)
            batch.payments_created += 1
            if claim:
                db.flush()
                _recalc_claim_money(db, claim)
        db.flush()

    if activities_csv is not None:
        for row in _read_csv(activities_csv):
            account_id = row.get("account_id", "").strip()
            norm = normalize_claim_number(row.get("claim_number", ""))
            claim = claim_index.get((account_id, norm))
            if not claim:
                warnings.append(f"Skipped activity for unknown claim {account_id}/{norm}")
                continue
            try:
                activity_date = parse_datetime(row.get("activity_date")) or datetime.utcnow()
            except ValueError as exc:
                warnings.append(f"Activity on {norm}: {exc}")
                continue
            activity_type = (row.get("type") or "Note").strip().title()
            if activity_type not in {"Call", "Email", "Chat", "Note"}:
                warnings.append(f"Activity type {activity_type!r} coerced to Note")
                activity_type = "Note"
            author = row.get("author", "").strip()
            matched_user = None
            if author:
                # Map "K. Nguyen" style names to seeded users when possible
                matched_user = (
                    db.query(User)
                    .filter(User.full_name.ilike(f"%{author.split()[-1]}%"))
                    .first()
                )
            db.add(
                Activity(
                    claim_id=claim.id,
                    activity_date=activity_date,
                    type=activity_type,
                    author_name=author or (matched_user.full_name if matched_user else "Import"),
                    user_id=matched_user.id if matched_user else None,
                    note=row.get("note", ""),
                )
            )
            batch.activities_created += 1

    batch.warnings_json = json.dumps(warnings)
    db.commit()
    db.refresh(batch)
    return batch


def import_summary_dict(batch: ImportBatch) -> dict[str, Any]:
    return {
        "batch_id": batch.id,
        "accounts_upserted": batch.accounts_upserted,
        "claims_created": batch.claims_created,
        "claims_updated": batch.claims_updated,
        "claims_skipped_older": batch.claims_skipped_older,
        "payments_created": batch.payments_created,
        "payments_duplicates": batch.payments_duplicates,
        "payments_unmatched": batch.payments_unmatched,
        "activities_created": batch.activities_created,
        "warnings": json.loads(batch.warnings_json or "[]"),
    }
