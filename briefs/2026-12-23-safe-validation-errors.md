---
id: 2026-12-23-safe-validation-errors
title: Stop malformed requests from echoing back what was sent
version: 1
status: ready
author: kaushikprasathr
builds_on: [none]
modules: [api]
---

# Stop malformed requests from echoing back what was sent

## Product intent
When a request fails validation, FastAPI's default 422 body repeats the caller's input in its
`input` field. If that input holds an SSN or a secret, the gateway sends it back, where it can end
up in client logs and error trackers. This brief replaces that body with one fixed body.

Success: no validation error from the gateway contains anything the caller sent. Valid requests
behave exactly as before.

## Users & roles
- API caller: gets the fixed error body for a malformed request. No caller can get a more detailed one.
- No other role is affected.

## Modules
- api: one app-wide handler for request validation errors. No policy rule is added or changed, so
  there is no new rule ID or priority.

## Requirements
**Behaviour**
- Every request validation failure, on any endpoint of the app, returns HTTP 422 with exactly this
  JSON body: `{"error": "invalid_request"}`.
- The body is constant. It contains no field names, positions, messages, error types or input.
- A malformed request makes zero provider calls.
- Input that cannot be written back as JSON gets the same 422: a wrong-type `NaN` or lone Unicode
  surrogate, or a body that is not valid UTF-8 and is not sent as JSON. Today these cause a 500,
  because the default handler fails while echoing them.

**Examples: 422 with the fixed body** (`S` stands for a sensitive value)

| Request to `POST /prompt` | Today |
|---|---|
| `{"promt": "S"}` (missing or misspelled field) | 422, leaks `S` |
| `{"S": 1}` (sensitive value used as a field name) | 422, leaks `S` |
| `{"prompt": ["S"]}`, `{"prompt": {"a": "S"}}` (wrong type) | 422, leaks `S` |
| `"S"`, `["S"]` (body is not an object) | 422, leaks `S` |
| `{"prompt": "S"}` sent as `text/plain` | 422, leaks `S` |
| `prompt=S` sent as form data | 422, leaks `S` |
| `{"prompt": "S` (broken JSON) | 422, no leak, different body |
| Empty body | 422, no leak, different body |
| `{"prompt": NaN}` | 500 |
| `{"prompt": ["S\ud800"]}` (JSON escape for a lone surrogate) | 500 |
| A body that is not valid UTF-8, sent as `text/plain`, as form data or with no content type | 500 |

**Examples: unchanged**

| Request | Result |
|---|---|
| `{"prompt": "hello"}` | 200, allow |
| `{"prompt": "hello", "extra": "x"}` | 200, allow; the extra field is still ignored |
| `{"prompt": ""}` | 200, allow |
| A prompt matching a rule | 403 with `decision` and `rule_id` |
| A body that is not valid UTF-8, sent as `application/json` | 400 with today's body, `{"detail": "There was an error parsing the body"}` |
| Unknown path, wrong method | 404, 405 with today's bodies |

**Files**
- The handler goes in a new file, `app/errors.py`, which exposes
  `register_error_handlers(app: FastAPI) -> None`.
- `app/main.py` (a shared file) changes only to import and call that function.
- `docs/knowledge/architecture.md` (a shared file) gets a short note on the fixed 422 body.
- Add `docs/features/2026-12-23-safe-validation-errors.md`.

## Tenancy & data
No change: the behaviour is the same for all callers. Nothing is stored or logged, so there is no
retention or residency impact.

## Security
- No part of a malformed request, including its field names, may be returned or logged.
- The handler logs nothing, and does not pass on the validation error's text or details.
- Secret-like or SSN-like test fixtures are fake and built from parts, following
  `docs/knowledge/conventions.md`.

## Non-functional requirements
No change: the handler returns a constant body and adds no meaningful work.

## Stack
Unchanged, see `docs/knowledge/architecture.md`. Uses FastAPI's own exception handler support; no new
library.

## Acceptance criteria
- **AC-1**: A body with `prompt` missing or misspelled returns 422 with exactly `{"error": "invalid_request"}`, including when the sensitive value is itself a field name.
- **AC-2**: A `prompt` of the wrong type (list, object) holding a sensitive value returns 422 with exactly the fixed body.
- **AC-3**: A JSON body that is not an object (string, list) returns 422 with exactly the fixed body.
- **AC-4**: A JSON body sent as `text/plain`, and a form-encoded body, each return 422 with exactly the fixed body.
- **AC-5**: Broken JSON and an empty body each return 422 with exactly the fixed body.
- **AC-6**: `{"prompt": NaN}` and a wrong-type `prompt` containing a lone surrogate each return 422 with exactly the fixed body, not a 500. So does a body that is not valid UTF-8 sent as `text/plain`, as form data (`application/x-www-form-urlencoded`) or with no content type.
- **AC-7**: For every malformed request in AC-1 to AC-6, the sensitive value (where one is sent) appears in neither the response body nor the response headers, and the provider is not called.
- **AC-8**: For every malformed request in AC-1 to AC-6, the application's own code emits no log records containing any part of the request body, including its field names. Log lines from the test client (`httpx`), which show the method and URL, do not count.
- **AC-9**: On a separate test app with a different endpoint and `register_error_handlers` applied, an invalid body, query parameter and path parameter each return 422 with exactly the fixed body.
- **AC-10**: Valid requests are unchanged: a harmless prompt, an empty prompt and a prompt with an extra field return 200 and call the provider once each; a prompt matching a rule returns 403 with exactly `decision` and `rule_id`.
- **AC-11**: A body sent as `application/json` that is not valid UTF-8 still returns 400, an unknown path 404 and a wrong method 405, each with the same body as before.

## Out of scope
- A rule that blocks US SSNs in well-formed prompts (a separate brief).
- The 500 returned when a valid string prompt contains a lone surrogate. It happens after the
  provider call and does not echo the prompt.
- Logging, counting or alerting on malformed requests.
- Changing the 400, 403, 404 or 405 bodies.
- Rejecting or inspecting extra fields.
- Updating the 422 format shown in `/docs` and `/openapi.json`.

## Assumptions
- **A-1**: No current caller depends on the details in FastAPI's default 422 body. Why: this is a
  miniature gateway with no known external callers, and the status code stays 422.
- **A-2 (accepted trade-off)**: Callers get no hint about what was wrong. Why: a constant body cannot
  leak, even when fields or validators are added later.
- **A-3 (accepted limitation)**: `/docs` and `/openapi.json` still describe FastAPI's default 422
  format. Why: it is inaccurate but leaks nothing, and fixing it would widen this brief.
- **A-4**: No decision record is needed. Why: this applies the existing rule in `AGENTS.md`, "Never
  log or return raw secrets or personal data".
- **A-5**: The small edits to `app/main.py` and `docs/knowledge/architecture.md` are allowed. Why: an
  app-wide handler must be registered on the app, and later runs need to know the error contract.

## Open questions
None.
