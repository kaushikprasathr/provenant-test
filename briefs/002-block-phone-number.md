# Brief v2 — also block phone numbers

Repo: provenant-test. Brief version: 2. Builds on brief v1; all v1 behavior must stay.

## Goal
Also block prompts that contain a phone number.

## Requirements
- Supported formats only: `+1 555 123 4567`, `+15551234567`, `555-123-4567`.
- Rule ID: `pii.phone_number`. Same 403 shape and zero provider calls as v1.
- If a prompt has both a secret and a phone number, return the secret rule.

## Acceptance criteria (must be tests)
- One test per supported format.
- v1 tests still pass unchanged.
- A normal number like "order 12345" is allowed.

## Out of scope
International formats beyond those listed.
