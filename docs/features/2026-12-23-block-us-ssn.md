# 2026-12-23: Block US Social Security numbers

- Rule: `pii.us_ssn`, priority 250. Decimal digits (including non-ASCII ones such as fullwidth or Arabic-Indic) grouped 3-2-4, written with dashes or with single spaces.
- Boundaries: no ASCII letter or digit directly before or after. Punctuation and non-ASCII letters still match.
- Allowed: other groupings, mixed or double separators, unseparated digits, and numbers glued to an ASCII letter or digit.
- Files: `app/rules/us_ssn.py`. Tests: `tests/test_2026_12_23_block_us_ssn.py` (AC-1 to AC-3, plus logging, memory, boundary and grouping cases).
- Security: zero provider calls on deny. The body is exactly `decision` and `rule_id`. The SSN and the prompt are not logged, and no copy of the prompt is kept.
- Assumptions and limits:
  - Mixed separators (one dash, one space) are not an SSN. This is a reading of the brief, which does not say.
  - "Digits" in the brief means any decimal digit; only the boundary characters are limited to ASCII.
  - Whether the number was really issued is not checked (area numbers 000, 666 and 900–999 are denied too).
  - Other countries' ID numbers are out of scope.
