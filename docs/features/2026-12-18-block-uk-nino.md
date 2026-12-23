# 2026-12-18: Block UK National Insurance numbers

- Rule: `pii.uk_national_insurance_number`, priority 240. Two uppercase ASCII prefix letters, six digits, one required suffix letter `A`–`D`. First prefix letter is not `D F I Q U V`; second is not `D F I O Q U V`; the prefix is not `BG GB NK KN TN NT ZZ` (checked as pairs). Written either unspaced (`AB123456C`) or as HMRC pairs separated by single U+0020 spaces (`AB 12 34 56 C`). The forms are never mixed.
- Boundaries and candidates: no ASCII letter or digit directly before or after. Punctuation, tab, newline and other whitespace still match. Every candidate is checked, so an invalid one never hides a later valid one.
- Allowed: lowercase, no suffix, suffix `E`–`Z`, irregular grouping, double spaces, other separators (dash, tab, etc.), `QQ 12 34 56 C`, and numbers glued to a letter or digit.
- Files: `app/rules/uk_national_insurance_number.py`. Tests: `tests/test_2026_12_18_block_uk_nino.py` (AC-1 to AC-10). Earlier rules win when a prompt matches more than one (AC-9).
- Security: zero provider calls on deny. The body is exactly `decision` and `rule_id`. Nothing is logged and no state is kept beyond compiled patterns. Fixtures are built from parts.
- Performance: fixed-length patterns with no nested quantifiers, so matching is linear. A 1 MB prompt is checked in under 2 s.
- Assumptions and limits:
  - Brief A-1 to A-7: lowercase, missing-suffix and irregular forms are allowed; the HMRC rules are the whole validity check; 240 is free.
  - "ASCII letter or digit" means `[A-Za-z0-9]`. `_`, non-ASCII letters and digits, and NBSP count as punctuation (same choice as `pii.iban`).
  - A paired NINO followed by a space and more text (`AB 12 34 56 C D`) is denied.
- Shared file: the "Priorities in use" line in `docs/knowledge/conventions.md` does not list 240 yet. The brief put that change out of scope, so it is left for the reviewer.
