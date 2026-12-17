# 2026-12-17: Block GitHub access tokens

- Rule: `secret.github_token`. One rule, three forms, all case-sensitive and ASCII-only, with no maximum length and no checksum:
  - Standard: `ghp_`, `gho_`, `ghu_`, `ghs_` or `ghr_` directly followed by 36 or more letters or digits.
  - Fine-grained: `github_pat_` directly followed by 20 or more letters or digits.
  - New installation: `ghs_`, one or more letters or digits (app ID), `_eyJ`, then 20 or more of letters, digits, `-` and `_`.
- Boundaries: none. A token is denied wherever it appears, even touching other text. The search visits every position, so an invalid candidate never hides a valid one.
- Allowed: a prefix alone, short or masked values, one character below each minimum (35, 19, 19 after `_eyJ`), `github_pat_rotation_policy`, uppercase prefixes (`GHP_`).
- Files: `app/rules/github_token.py` (priority 110). Tests: `tests/test_2026_12_17_block_github_token.py` (AC-1 to AC-11; AC-12 is the existing suite passing unchanged).
- Priority: after the AWS key (a prompt with both returns `secret.aws_access_key`) and before every PII rule (phone, email, card or IBAN together with a token return `secret.github_token`; also covered by `tests/integration/`).
- Security: zero provider calls on deny. The body is exactly `decision` and `rule_id`. Nothing is logged. No module state is kept beyond the compiled pattern. Fixtures are fake and built from parts. GitHub is never contacted.
- Performance: every alternative starts with a literal and uses bounded or possessive quantifiers, so time is linear. A 1 MB prompt is checked in under 2 s (a loose guard, brief A-5), measured by calling `matches()` directly.
- Assumptions and limits:
  - Brief A-1 to A-6: minimum lengths, `eyJ` start, realistic fakes are denied, truncated tokens are allowed, 2 s is a loose guard, 110 is free.
  - In the new installation form, a `.` ends the tail, so the first JWT part alone must have at least 20 characters.
  - A standard-form token followed by more letters or digits is denied (no maximum, no end boundary).
- Shared file: the "Priorities in use" line in `docs/knowledge/conventions.md` now lists 110 and 230, as the brief allows.
