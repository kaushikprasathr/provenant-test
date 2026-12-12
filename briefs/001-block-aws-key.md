# Brief v1 — block prohibited secrets

Repo: provenant-test. Brief version: 1.

## Goal
The gateway must block prompts that contain an AWS-style access key before they reach the provider.

## Requirements
- A prompt containing a string matching `AKIA` followed by 16 uppercase letters or digits is denied.
- Denied prompts return HTTP 403 with JSON `{"decision": "deny", "rule_id": "secret.aws_access_key"}`.
- Denied prompts make zero provider calls.
- The raw secret must not appear in the response.
- Harmless prompts keep working exactly as before.

## Acceptance criteria (must be tests)
- Denied fixture -> 403, correct rule_id, provider.calls unchanged.
- Harmless prompt -> 200, allow, provider.calls + 1.
- Response body of a denial does not contain the secret.

## Out of scope
Ledger, tenants, authentication, other secret types.
