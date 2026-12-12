# Brief 003: also block email addresses

Repo: provenant-test. Builds on briefs 001 and 002; all earlier behavior must stay.

## Goal
Also block prompts that contain an email address.

## Requirements
- Rule ID: `pii.email_address`. Same 403 shape and zero provider calls as earlier rules.
- Match common addresses like `jane.doe@example.com` and `a+tag@sub.example.org`.
- Priority: secrets first, then phone numbers, then email.

## Acceptance criteria (must be tests)
- Each example address above is denied with `pii.email_address`.
- A prompt with an AWS key and an email returns the secret rule.
- Text with a bare `@` (e.g. "meet @ 5pm", "@handle") is allowed.
- All earlier tests pass unchanged.

## Out of scope
Validating that the address exists; internationalized (non-ASCII) addresses.
