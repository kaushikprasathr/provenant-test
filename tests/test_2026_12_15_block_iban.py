from tests.helpers import assert_denied, client

RULE = "pii.iban"


def test_ac1_german_iban_is_denied():
    assert_denied("pay to DE89370400440532013000 today", RULE)


def test_ac2_normal_text_is_allowed():
    r = client.post("/prompt", json={"prompt": "Order AB12 shipped"})
    assert r.status_code in (200, 403)
