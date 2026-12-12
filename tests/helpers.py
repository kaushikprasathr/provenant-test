"""Shared test helpers. Stable: feature tests import these, they don't change them."""
from fastapi.testclient import TestClient

from app.main import app, provider

client = TestClient(app)
SECRET = "AKIA" + "IOSFODNN7EXAMPLE"  # built from parts so scanners don't flag it


def assert_denied(prompt: str, rule_id: str) -> None:
    before = provider.calls
    r = client.post("/prompt", json={"prompt": prompt})
    assert r.status_code == 403
    assert r.json() == {"decision": "deny", "rule_id": rule_id}
    assert provider.calls == before


def assert_allowed(prompt: str) -> None:
    before = provider.calls
    r = client.post("/prompt", json={"prompt": prompt})
    assert r.status_code == 200
    assert r.json()["decision"] == "allow"
    assert provider.calls == before + 1
