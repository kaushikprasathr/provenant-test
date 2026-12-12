from tests.helpers import assert_allowed, assert_denied


def test_phone_plus1_spaced_is_denied():
    assert_denied("call me at +1 555 123 4567 please", "pii.phone_number")


def test_phone_plus1_compact_is_denied():
    assert_denied("call +15551234567", "pii.phone_number")


def test_phone_dashed_is_denied():
    assert_denied("call 555-123-4567", "pii.phone_number")


def test_normal_number_is_forwarded():
    assert_allowed("order 12345")


def test_overlong_digit_run_is_forwarded():
    assert_allowed("555-123-45678")
