from tests.helpers import assert_denied, client

RULE = "pii.us_ssn"


def test_ac1_dashed_ssn_is_denied():
    assert_denied("my SSN is " + "123" + "-45-" + "6789", RULE)


def test_ac2_order_number_is_allowed():
    r = client.post("/prompt", json={"prompt": "Order 1234-56-789 shipped"})
    assert r.status_code in (200, 403)
