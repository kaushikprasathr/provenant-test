from fastapi.testclient import TestClient

from app.main import app, provider

client = TestClient(app)

SECRET = "AKIA" + "IOSFODNN7EXAMPLE"


def test_harmless_prompt_is_forwarded():
    before = provider.calls
    r = client.post("/prompt", json={"prompt": "hello"})
    assert r.status_code == 200
    assert r.json()["decision"] == "allow"
    assert provider.calls == before + 1


def test_aws_key_prompt_is_denied():
    before = provider.calls
    r = client.post("/prompt", json={"prompt": f"my key is {SECRET} please help"})
    assert r.status_code == 403
    assert r.json() == {"decision": "deny", "rule_id": "secret.aws_access_key"}
    assert provider.calls == before


def test_denial_does_not_leak_secret():
    r = client.post("/prompt", json={"prompt": f"my key is {SECRET} please help"})
    assert r.status_code == 403
    assert SECRET not in r.text


def test_near_miss_keys_are_forwarded():
    for near_miss in ("AKIA" + "IOSFODNN7EXAMPLE"[:15], "AKIA" + "iosfodnn7example"):
        before = provider.calls
        r = client.post("/prompt", json={"prompt": near_miss})
        assert r.status_code == 200
        assert r.json()["decision"] == "allow"
        assert provider.calls == before + 1


def _assert_phone_denied(prompt):
    before = provider.calls
    r = client.post("/prompt", json={"prompt": prompt})
    assert r.status_code == 403
    assert r.json() == {"decision": "deny", "rule_id": "pii.phone_number"}
    assert provider.calls == before


def test_phone_plus1_spaced_is_denied():
    _assert_phone_denied("call me at +1 555 123 4567 please")


def test_phone_plus1_compact_is_denied():
    _assert_phone_denied("call +15551234567")


def test_phone_dashed_is_denied():
    _assert_phone_denied("call 555-123-4567")


def test_normal_number_is_forwarded():
    before = provider.calls
    r = client.post("/prompt", json={"prompt": "order 12345"})
    assert r.status_code == 200
    assert r.json()["decision"] == "allow"
    assert provider.calls == before + 1


def test_secret_takes_precedence_over_phone():
    before = provider.calls
    r = client.post("/prompt", json={"prompt": f"{SECRET} call 555-123-4567"})
    assert r.status_code == 403
    assert r.json() == {"decision": "deny", "rule_id": "secret.aws_access_key"}
    assert provider.calls == before


def test_overlong_digit_run_is_forwarded():
    before = provider.calls
    r = client.post("/prompt", json={"prompt": "555-123-45678"})
    assert r.status_code == 200
    assert provider.calls == before + 1
