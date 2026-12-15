# 2026-12-15: Block IBANs

- Rule: `pii.iban`. Two uppercase ASCII letters, two digits, then 11–30 `[A-Z0-9]` (15–34 characters, spaces not counted), passing the ISO 13616 mod-97 checksum. Written either with no spaces, or as groups of four separated by single spaces with a last group of 1–4. A grouped candidate may end at any group boundary, so trailing groups such as a year are tolerated.
- Boundaries: no ASCII letter or digit directly before or after; touching punctuation still matches. Every candidate is checked: grouped candidates are found with a non-consuming lookahead, so an invalid candidate never hides a valid one.
- Allowed: short codes (`AB12`, `DE89`), checksum failures, irregular grouping, two or more spaces or other separators, lowercase, IBANs directly next to a letter or digit.
- Files: `app/rules/iban.py` (priority 230). Tests: `tests/test_2026_12_15_block_iban.py` (AC-1 to AC-10).
- Priority: after the AWS key, phone, email and card rules. A prompt that also contains one of those returns that rule's ID (AC-9, and `tests/integration/`).
- Security: zero provider calls on deny. The body is exactly `decision` and `rule_id`. Nothing is logged. No state is kept at module level (no caches). Fixtures are built from parts.
- Performance: bounded quantifiers and a mod-97 checksum computed group by group, so time is linear. A 1 MB prompt is checked in under 2 s (a loose guard, brief A-4), measured by calling `matches()` directly.
- Assumptions and limits:
  - Brief A-1 to A-3: mistyped IBANs are allowed, lowercase is allowed, irregular spacing is allowed.
  - "Space" is only ASCII U+0020; tabs, newlines and other whitespace act like punctuation (valid boundaries).
  - Only ASCII letters and digits block a match at the edges.
  - A grouped candidate may start at any group inside a longer chain.
  - An unspaced IBAN followed by a space and more text is denied; the two forms are never mixed.
  - Only mod 97 == 1 is checked: no check-digit range or country length checks.
- Shared file: the "Priorities in use" line in `docs/knowledge/conventions.md` does not list 230 yet. This brief did not allow that change, so it is left for the reviewer.
