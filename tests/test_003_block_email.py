from tests.helpers import SECRET, assert_allowed, assert_denied


def test_simple_email_is_denied():
    assert_denied("email me at jane.doe@example.com", "pii.email_address")


def test_plus_tag_subdomain_email_is_denied():
    assert_denied("write to a+tag@sub.example.org please", "pii.email_address")


def test_aws_key_and_email_returns_secret_rule():
    assert_denied(f"my key is {SECRET}, mail jane.doe@example.com", "secret.aws_access_key")


def test_phone_and_email_returns_phone_rule():
    assert_denied("call 555-123-4567 or mail jane.doe@example.com", "pii.phone_number")


def test_bare_at_sign_is_forwarded():
    assert_allowed("meet @ 5pm")


def test_handle_is_forwarded():
    assert_allowed("@handle")
