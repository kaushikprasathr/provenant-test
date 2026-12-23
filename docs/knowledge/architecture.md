# Architecture

- `app/main.py`: FastAPI app. `POST /prompt` calls `check_prompt` first. A rule hit
  returns `403 {"decision": "deny", "rule_id": ...}`, and the provider is never called.
- `app/rules/`: one module per rule. `app/rules/__init__.py` discovers them and sorts
  them by `PRIORITY`. `check_prompt(prompt) -> rule_id | None` returns the first hit.
  It returns the rule ID only, never the matched text.
- `app/errors.py`: `register_error_handlers(app)`. Every request validation failure returns
  the constant `422 {"error": "invalid_request"}`, which never contains or logs caller input.
- Surrogate check: `PromptIn.prompt` (in `app/main.py`) rejects any code point U+D800 to U+DFFF
  with that 422. It runs during validation, so before the rules: rules and the provider only see
  valid text. Extra fields are not checked. For invalid bytes in a UTF-8 JSON body, raw surrogate
  bytes (`ED A0 80` to `ED BF BF`) parse and get the 422; any other invalid bytes, alone or with
  them, get FastAPI's `400 {"detail": "There was an error parsing the body"}`.
- `app/provider.py`: `ProviderStub`. It counts `calls`, so tests can prove zero calls on a deny.
- `tests/helpers.py`: shared `client`, `SECRET`, `assert_denied`, `assert_allowed`.
- `tests/test_<brief>.py`: feature tests, one file per brief.
- `tests/integration/`: cross-feature tests over all rules (unique IDs and priorities,
  every example denied without leaking, higher priority wins). New rules are included
  automatically through their `EXAMPLES`.
