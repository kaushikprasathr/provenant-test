from tests.helpers import SECRET, assert_allowed, assert_denied, client


def test_harmless_prompt_is_forwarded():
    assert_allowed("hello")


def test_aws_key_prompt_is_denied():
    assert_denied(f"my key is {SECRET} please help", "secret.aws_access_key")


def test_denial_does_not_leak_secret():
    r = client.post("/prompt", json={"prompt": f"my key is {SECRET} please help"})
    assert r.status_code == 403
    assert SECRET not in r.text


def test_near_miss_keys_are_forwarded():
    for near_miss in ("AKIA" + "IOSFODNN7EXAMPLE"[:15], "AKIA" + "iosfodnn7example"):
        assert_allowed(near_miss)
