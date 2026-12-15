import logging
import time

import pytest

from app.rules import credit_card
from tests.helpers import SECRET, assert_allowed, assert_denied, client

RULE = "pii.credit_card"

VISA13 = "4222" + "222222" + "222"
DINERS14 = "3056" + "9309" + "025904"
AMEX15 = "3782" + "822463" + "10005"
VISA16 = "4111" + "1111" * 3
UNIONPAY19 = "6205" + "5000" + "0000" + "0000" + "004"
LUHN_FAIL16 = "4111" + "1111" * 2 + "1112"
TIMESTAMP13 = "1765" + "756800" + "006"
OVERLONG20 = VISA16 + "0000"

assert all(credit_card._luhn_ok(n) for n in (VISA13, DINERS14, AMEX15, VISA16, UNIONPAY19, TIMESTAMP13))
assert not credit_card._luhn_ok(LUHN_FAIL16)


def grouped(digits: str, sizes: tuple[int, ...], sep: str) -> str:
    parts, pos = [], 0
    for n in sizes:
        parts.append(digits[pos : pos + n])
        pos += n
    assert pos == len(digits)
    return sep.join(parts)


LAYOUTS = [
    (VISA16, (4, 4, 4, 4)),
    (AMEX15, (4, 6, 5)),
    (DINERS14, (4, 6, 4)),
    (UNIONPAY19, (4, 4, 4, 4, 3)),
]


def test_ac1_unseparated_lengths_denied():
    for n in (VISA13, DINERS14, AMEX15, VISA16, UNIONPAY19):
        assert_denied(n, RULE)


@pytest.mark.parametrize("sep", [" ", "-"])
@pytest.mark.parametrize("digits,sizes", LAYOUTS)
def test_ac2_grouped_layouts_denied(digits, sizes, sep):
    assert_denied(grouped(digits, sizes, sep), RULE)


def test_ac3_denial_has_no_provider_call_and_no_card_data(caplog):
    prompt = f"card {VISA16} thanks"
    assert_denied(prompt, RULE)
    with caplog.at_level(logging.DEBUG):
        r = client.post("/prompt", json={"prompt": prompt})
    assert set(r.json()) == {"decision", "rule_id"}
    assert not any(c.isdigit() for c in r.text)
    assert VISA16 not in caplog.text
    assert VISA16[-4:] not in caplog.text


def test_ac4_luhn_failure_allowed():
    assert_allowed(LUHN_FAIL16)


def test_ac5_luhn_valid_starting_with_1_allowed():
    assert_allowed(TIMESTAMP13)


def test_ac6_mixed_separators_and_unlisted_grouping_allowed():
    assert_allowed(grouped(VISA16, (4, 4, 4, 4), " ").replace(" ", "-", 1))
    assert_allowed(grouped(VISA16, (2, 2, 2, 2, 2, 2, 2, 2), " "))


def test_ac7_touching_text_and_expiry_cvv_denied():
    assert_denied(f"card:{VISA16}.", RULE)
    assert_denied(f"card{VISA16}x", RULE)
    assert_denied(f"{grouped(VISA16, (4, 4, 4, 4), ' ')} 12/27 123", RULE)


def test_ac8_overlong_run_and_decimal_part_allowed():
    assert_allowed(OVERLONG20)
    assert_allowed("0." + VISA16)


def test_ac9_partial_and_masked_allowed():
    assert_allowed("card ending in " + VISA16[-4:])
    assert_allowed("**** **** **** " + VISA16[-4:])


def test_ac10_invalid_candidate_does_not_hide_valid_one():
    assert_denied(f"{LUHN_FAIL16} then {VISA16}", RULE)
    assert_denied("2222 " + grouped(VISA16, (4, 4, 4, 4), " ") + " 1111", RULE)


def test_ac11_lower_priority_number_rule_wins():
    assert_denied(f"card {VISA16} key {SECRET}", "secret.aws_access_key")
    assert_denied(f"card {VISA16} call 555-123-4567", "pii.phone_number")
    assert_denied(f"card {VISA16} mail jane.doe@example.com", "pii.email_address")


@pytest.mark.parametrize(
    "prompt",
    [
        (LUHN_FAIL16) * 65536,
        "2222 " * 209716,
        "2222-" * 209716,
    ],
    ids=["digit-run", "space-groups", "dash-groups"],
)
def test_ac12_large_digit_heavy_prompt_is_fast(prompt):
    assert len(prompt) >= 1_000_000
    start = time.perf_counter()
    result = credit_card.matches(prompt)
    elapsed = time.perf_counter() - start
    assert result is False
    assert elapsed < 2.0
