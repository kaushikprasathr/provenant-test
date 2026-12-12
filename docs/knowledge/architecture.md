# Architecture

- `app/main.py` — FastAPI app. `POST /prompt` calls `check_prompt` first; a rule hit
  returns `403 {"decision": "deny", "rule_id": ...}` and the provider is never called.
- `app/rules.py` — `check_prompt(prompt) -> rule_id | None`. Rules run in priority order;
  the first hit wins. Returns the rule ID only, never the matched text.
- `app/provider.py` — `ProviderStub`; counts `calls` so tests can prove zero calls on deny.
- `tests/` — pytest with FastAPI `TestClient`. Compare `provider.calls` before/after.
