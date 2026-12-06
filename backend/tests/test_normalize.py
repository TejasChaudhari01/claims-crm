from datetime import date
from decimal import Decimal

import pytest

from app.services.normalize import (
    compute_appeal_deadline,
    normalize_claim_number,
    normalize_payer_name,
    normalize_reference,
    parse_date,
    parse_money,
)


def test_normalize_claim_number_strips_padding_and_spaces():
    assert normalize_claim_number("  001895285") == "1895285"
    assert normalize_claim_number("0001895285") == "1895285"
    assert normalize_claim_number("437517A") == "437517A"


def test_parse_money_currency_formats():
    assert parse_money("$3,200.00") == Decimal("3200.00")
    assert parse_money("7375.03") == Decimal("7375.03")


def test_parse_date_mixed_formats_and_sentinels():
    assert parse_date("07/21/2026") == date(2026, 7, 21)
    assert parse_date("2026-08-24") == date(2026, 8, 24)
    assert parse_date("01/01/1900") is None
    assert parse_date("1999-01-01") is None
    assert parse_date("") is None


def test_payer_and_reference_normalization():
    assert normalize_payer_name("Pioneer Mutual Health  ") == "Pioneer Mutual Health"
    assert normalize_payer_name("BLUEBONNET EMPLOYEE HEALTH") == "Bluebonnet Employee Health"
    assert normalize_reference(" pmt-243161") == "PMT-243161"


def test_appeal_deadline():
    assert compute_appeal_deadline(date(2026, 6, 29)) == date(2026, 12, 26)


def test_parse_money_rejects_garbage():
    with pytest.raises(ValueError):
        parse_money("abc")
