# 002: Block phone numbers

- Rule: `pii.phone_number`. Formats only: `+1 555 123 4567`, `+15551234567`, `555-123-4567`.
- Digit lookarounds: not matched inside longer digit runs. "order 12345" is allowed.
- Files: `app/rules/phone_number.py` (priority 200). Tests: `tests/test_002_block_phone_number.py`.
- Priority: after secrets (a prompt with both returns `secret.aws_access_key`; checked in `tests/integration/`).
- Built by factory run `20261212-154815-ccbf` (local spike).
