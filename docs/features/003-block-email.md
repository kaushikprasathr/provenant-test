# 003: Block email addresses

- Rule: `pii.email_address`. Local part `[A-Za-z0-9._%+-]+`, then `@`, then dotted domain labels ending in an alphabetic TLD of 2+ letters. A lookbehind requires the match to start at a token boundary.
- Allowed: a bare `@` ("meet @ 5pm") and handles ("@handle").
- Files: `app/rules/email_address.py` (priority 210). Tests: `tests/test_003_block_email.py`.
- Priority: after secrets and phone numbers. AWS key + email returns `secret.aws_access_key`; phone + email returns `pii.phone_number` (tested in the feature tests; also covered generically by `tests/integration/`).
- Assumptions and limits:
  - Dotless hosts (`user@localhost`), IP-literal domains and quoted local parts are not matched.
  - Address syntax and existence are not validated (e.g. consecutive dots in the local part still match).
  - Non-ASCII addresses are out of scope; behavior for them is unspecified.
  - `docs/knowledge/conventions.md` "Priorities in use" does not list 210 yet; left for the reviewer.
