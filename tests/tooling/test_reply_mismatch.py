"""A reply that doesn't match its model must not leak: the framework's own error message contains the reply."""
import logging

from fastapi.testclient import TestClient

from app import main

MARKER = "private-text-7f3a"


def test_mismatched_reply_is_not_returned_or_logged(monkeypatch, caplog):
    monkeypatch.setattr(main.provider, "complete", lambda prompt: {"text": MARKER})
    client = TestClient(main.app, raise_server_exceptions=False)
    with caplog.at_level(logging.DEBUG):
        response = client.post("/prompt", json={"prompt": "hello"})
    assert response.status_code == 500
    assert response.json() == {"error": "internal_error"}
    assert MARKER not in caplog.text
    assert "does not match its description" in caplog.text
