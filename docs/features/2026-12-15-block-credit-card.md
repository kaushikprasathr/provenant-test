# 2026-12-15: Block credit card numbers

- Rule: `pii.credit_card`. 13–19 ASCII digits, first digit 2–6, Luhn-valid. Either unseparated, or grouped 4-4-4-4 / 4-6-5 / 4-6-4 / 4-4-4-4-3 with one single space or one single dash used throughout.
- Boundaries: not directly next to another digit, not the decimal part of a number (`digit.` before it). Touching letters or punctuation still matches. Every candidate is checked, including overlapping ones, through non-consuming lookahead patterns, so an invalid candidate never hides a later valid one.
- Allowed: Luhn failures, numbers starting with 1 (e.g. millisecond timestamps), mixed separators, unlisted groupings, runs over 19 digits, decimal parts, masked or partial cards.
- Files: `app/rules/credit_card.py` (priority 220). Tests: `tests/test_2026_12_15_block_credit_card.py` (AC-1 to AC-12; AC-13 is the existing suite passing unchanged).
- Priority: after the AWS key, phone and email rules. Combinations return those rules' IDs (tested in AC-11; also covered generically by `tests/integration/`).
- Security: zero provider calls on deny. The body is exactly `decision` and `rule_id`. Nothing is logged. No test-card bypass list. Fixtures are built from parts.
- Performance: patterns use only bounded quantifiers (linear time). A 1 MB digit-heavy prompt is checked in under 2 s (a loose guard, brief A-4).
- Assumptions and limits:
  - Brief A-1 to A-3: mistyped cards are allowed, some non-card identifiers (e.g. IMEIs starting with 35) are denied, unlisted groupings are allowed.
  - `\d` is ASCII-only; non-ASCII digits are never part of a candidate.
  - Only the decimal part is excluded: `4111111111111111.5` (integer part before a dot) is still denied.
  - A candidate may start at any group inside a longer separated digit chain.
  - AC-12 is measured by calling `matches()` directly.
- Shared file: the "Priorities in use" line in `docs/knowledge/conventions.md` now lists 210 and 220, as the brief allows.
