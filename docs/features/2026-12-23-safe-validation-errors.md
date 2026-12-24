# Safe validation errors (2026-12-23-safe-validation-errors)

## What it does
Every request validation failure, on any endpoint, returns `422 {"error": "invalid_request"}`.
The body is constant: no input, field names, positions, messages or error types. `NaN`, lone
surrogates and non-UTF-8 bodies that are not sent as JSON now get this 422 instead of a 500.

## Rules
None added or changed, so there is no rule ID or priority. The handler logs nothing, and a
malformed request makes zero provider calls.

## Files
- `app/errors.py`: `register_error_handlers(app)`, called from `app/main.py`.
- `docs/knowledge/architecture.md`: note on the fixed 422 body.
- Tests: `tests/test_2026_12_23_safe_validation_errors.py` (AC-1 to AC-11).

## Unchanged
The 400 for non-UTF-8 sent as `application/json`, the 403, 404 and 405 bodies, and valid
requests. Extra fields are still ignored.

## Assumptions and limits
- A-1: no current caller depends on the details in FastAPI's default 422 body.
- A-2 (accepted trade-off): callers get no hint about what was wrong.
- A-3 (resolved on 2026-12-24): `/docs` and `/openapi.json` now show our own 422 format (`app/replies.py`).
- A-4: no decision record; this applies the `AGENTS.md` rule on never logging or returning
  raw secrets or personal data.
- A-5: the small edits to `app/main.py` and `docs/knowledge/architecture.md` are allowed.
- Out of scope: the 500 after the provider call for a valid string prompt holding a lone surrogate.
