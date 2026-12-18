---
id: 2026-12-18-block-uk-nino
title: Block prompts containing a UK National Insurance number
version: 1
status: ready
author: kaushikprasathr
builds_on: [none]
modules: [policy]
---

# Block prompts containing a UK National Insurance number

## Product intent
Stop any API caller from sending a UK National Insurance number (NINO) to the AI provider.
The whole prompt is denied, not masked, following `docs/decisions/0001-deny-before-provider.md`.

Success: prompts with a NINO in a supported form never leave the gateway, while order codes and
references that only look like a NINO (wrong letters, no suffix, irregular spacing) still pass.

## Users & roles
- API caller: every caller of `POST /prompt` is subject to the rule. No exemptions.
- No admin override and no other role is affected.

## Modules
- policy: one new rule module in `app/rules/`, discovered automatically. No other module changes.

## Requirements
**Rule**
- Rule ID `pii.uk_national_insurance_number`, priority `240`, in a new module
  `app/rules/uk_national_insurance_number.py`.
- A match returns HTTP 403 with `{"decision": "deny", "rule_id": "pii.uk_national_insurance_number"}`
  and makes zero provider calls.
- If the prompt also matches an existing rule (AWS key, GitHub token, phone number, email, card
  number, IBAN), that rule's ID is returned, because it has a lower priority number.

**What counts as a NINO** (all must hold)
- Two uppercase ASCII prefix letters, six ASCII digits, one uppercase suffix letter.
- First prefix letter is not `D`, `F`, `I`, `Q`, `U` or `V`.
- Second prefix letter is not `D`, `F`, `I`, `O`, `Q`, `U` or `V`.
- The prefix is not `BG`, `GB`, `NK`, `KN`, `TN`, `NT` or `ZZ`.
- The suffix letter is `A`, `B`, `C` or `D`, and it is required.
- It is written in exactly one of these forms:
  - No spaces: `AB123456C`.
  - HMRC pairs, each separated by one single ASCII space (U+0020): `AB 12 34 56 C`.
- Only the ASCII space separates pairs. Tabs, newlines and other whitespace act like punctuation.

**Boundaries**
- The NINO must not be directly preceded or followed by an ASCII letter or digit.
- Touching punctuation or other whitespace (tab, newline) does not prevent a match.
- Every candidate in the prompt is checked. An invalid candidate must not hide a later valid one.

**Examples: denied**

| Input | Why |
|---|---|
| `AB123456C` | No spaces |
| `my NI number is CE 10 37 59 A` | HMRC pairs with single spaces |
| `NA123456B` | Valid prefix, suffix B |
| `JT 98 76 54 D` | Pairs, suffix D |
| `nino:AB123456C.` | Touches punctuation |
| `AB123456C\tthanks` | Followed by a tab |
| `QQ123456C or AB123456D` | First candidate invalid, second valid |

**Examples: allowed**

| Input | Why |
|---|---|
| `QQ 12 34 56 C` | HMRC's sample number: `Q` is never a valid first letter |
| `DA123456C` | First letter `D` not allowed |
| `AO123456C` | Second letter `O` not allowed |
| `GB123456A`, `TN123456A` | Excluded prefixes |
| `AB123456E` | Suffix not A–D |
| `AB123456` | No suffix |
| `ab123456c` | Lowercase |
| `AB 123456 C`, `AB12 34 56C` | Irregular grouping |
| `AB  12 34 56 C` | Two spaces between pairs |
| `AB-12-34-56-C` | Separator other than a single space |
| `XAB123456C`, `AB123456C7` | Directly next to a letter or digit |
| `Order AB12 shipped` | Too short |

**Documentation**
- Add `docs/features/2026-12-18-block-uk-nino.md`.

## Tenancy & data
No change: the rule is the same for all callers, with no tenant-specific behaviour. Nothing is
stored or logged, so there is no retention or residency impact.

## Security
- Inspection runs before the provider call; a denial makes zero provider calls.
- The NINO, or any part of it, must never be logged or returned. The denial body contains exactly
  `decision` and `rule_id`.
- The rule keeps no prompt or match in memory after the check.
- NINO-like test fixtures are built from parts where `docs/knowledge/conventions.md` requires it.

## Non-functional requirements
- The rule must not hang on very large input: checking a 1 MB prompt of letters, digits and
  spaces takes under 2 seconds in the test environment.
- No other latency, scale or cost target.

## Stack
Unchanged, see `docs/knowledge/architecture.md`. Plain Python `re`; no new library.

## Acceptance criteria
- **AC-1**: Valid NINOs without spaces (`AB123456C`, `NA123456B`) are each denied with 403 and `pii.uk_national_insurance_number`.
- **AC-2**: Valid NINOs written as HMRC pairs with single spaces (`CE 10 37 59 A`, `JT 98 76 54 D`) are denied with `pii.uk_national_insurance_number`.
- **AC-3**: NINOs with a disallowed first letter (`DA123456C`), disallowed second letter (`AO123456C`), excluded prefix (`GB123456A`, `TN123456A`) or HMRC's sample `QQ 12 34 56 C` are allowed and reach the provider.
- **AC-4**: A NINO with a suffix outside A–D (`AB123456E`) or with no suffix (`AB123456`) is allowed.
- **AC-5**: A denial makes zero provider calls, and its body contains exactly `decision` and `rule_id`, with no part of the NINO.
- **AC-6**: A NINO touching punctuation or followed by a tab is denied; one directly preceded or followed by a letter or digit is allowed.
- **AC-7**: Lowercase NINOs, irregular grouping (`AB 123456 C`, `AB12 34 56C`), two spaces between pairs, and dashes as separators are allowed.
- **AC-8**: A prompt with an invalid NINO-like candidate followed by a valid NINO is denied with `pii.uk_national_insurance_number`.
- **AC-9**: A prompt with a NINO plus an AWS key, a GitHub token, a phone number, an email address, a card number or an IBAN returns that other rule's ID.
- **AC-10**: The rule checks a 1 MB prompt of letters, digits and spaces in under 2 seconds.

## Out of scope
- Masking NINOs instead of denying the prompt.
- Scanning provider responses.
- Lowercase NINOs, the no-suffix form, and separators other than a single space.
- Checking that a NINO was actually issued.
- Temporary reference numbers (TRNs).
- Other UK identifiers: NHS numbers, tax reference numbers (UTRs), passport numbers.
- Updating the "Priorities in use" line in `docs/knowledge/conventions.md` (a shared file).

## Assumptions
- **A-1 (accepted risk)**: Lowercase NINOs are allowed. Why: NINOs are printed in uppercase, and the IBAN rule made the same choice.
- **A-2 (accepted risk)**: NINOs written without the suffix letter are allowed. Why: "two letters plus six digits" matches many order and reference codes.
- **A-3 (accepted risk)**: NINOs with irregular spacing or other separators are allowed. Why: joining letters and digits across arbitrary separators would create false matches in ordinary text.
- **A-4**: The HMRC allocation rules listed above are the complete validity check; no list of issued prefixes is used.
- **A-5**: The 2-second limit is a loose guard against runaway matching, not a product latency target.
- **A-6**: Priority 240 is free (in use: 100, 110, 200, 210, 220, 230).
- **A-7**: No overlap with existing rules is expected: a NINO has six digits, fewer than the phone (10) and card (13–19) rules need.

## Open questions
None.
