---
id: 2026-12-15-block-iban
title: Block prompts containing an IBAN
version: 1
status: ready
author: kaushikprasathr
builds_on: [001-block-aws-key, 002-block-phone-number, 003-block-email, 2026-12-15-block-credit-card]
modules: [policy]
---

# Block prompts containing an IBAN

## Product intent
Stop any API caller from sending an international bank account number (IBAN) to the AI provider.
The whole prompt is denied, not masked, following `docs/decisions/0001-deny-before-provider.md`.

Success: prompts with an IBAN in a supported form never leave the gateway, and short codes that
look like the start of an IBAN (order codes, room numbers, references) still pass.

## Users & roles
- API caller: every caller of `POST /prompt` is subject to the rule. No exemptions.
- No admin override and no other role is affected.

## Modules
- policy: one new rule module in `app/rules/`, discovered automatically. No other module changes.

## Requirements
**Rule**
- Rule ID `pii.iban`, priority `230`, in a new module `app/rules/iban.py`.
- A match returns HTTP 403 with `{"decision": "deny", "rule_id": "pii.iban"}` and makes zero
  provider calls.
- If the prompt also matches an existing rule (AWS key, phone number, email, card number), that
  rule's ID is returned, because it has a lower priority number.

**What counts as an IBAN** (all must hold)
- Two uppercase ASCII letters (country code), then two digits (check digits), then 11 to 30
  uppercase ASCII letters or digits. Total length 15 to 34 characters, ignoring spaces.
- It passes the IBAN checksum (ISO 13616, "mod 97"): move the first four characters to the end,
  replace each letter with two digits (A = 10 … Z = 35); the number modulo 97 must equal 1.
- It is written in one of these forms:
  - No spaces.
  - Groups of four characters separated by one single space, as printed on bank statements.
    The last group may have 1 to 4 characters.
- More groups may follow an IBAN (for example a year or an amount: `BE68 5390 0754 7034 2026`).
  A grouped candidate may therefore end at any group boundary: the prompt is denied if any
  such candidate passes all the checks above.

**Boundaries**
- The IBAN must not be directly preceded or followed by an ASCII letter or digit.
- Touching punctuation does not prevent a match.
- Every candidate in the prompt is checked. An invalid candidate must not hide a later valid one.

**Examples: denied**

| Input | Why |
|---|---|
| `DE89370400440532013000` | German IBAN, no spaces |
| `GB82WEST12345698765432` | UK IBAN with letters inside |
| `FR1420041010050500013M02606` | French IBAN, 27 characters |
| `NL91ABNA0417164300` | Dutch IBAN, 18 characters |
| `pay to DE89 3704 0044 0532 0130 00 today` | Groups of four with single spaces |
| `GB82 WEST 1234 5698 7654 32` | Grouped, last group has 2 characters |
| `BE68 5390 0754 7034 2026 rent` | Grouped IBAN followed by another group of four |
| `iban:DE89370400440532013000.` | Touches punctuation |
| `DE89370400440532013001 or DE89370400440532013000` | Second candidate is valid |

**Examples: allowed**

| Input | Why |
|---|---|
| `Order AB12 shipped` | Too short: a code, not an IBAN |
| `Ref DE89 confirmed`, `Gate GB82 is open` | Too short, even with a real country code |
| `DE89370400440532013001` | Fails the checksum |
| `DE89 37040044 0532013000` | Irregular grouping |
| `DE89  3704 0044 0532 0130 00` | Two spaces between groups |
| `XDE89370400440532013000` | Preceded by a letter |
| `de89370400440532013000` | Lowercase (see A-2) |

**Documentation**
- Add `docs/features/2026-12-15-block-iban.md`.

## Tenancy & data
No change: the rule is the same for all callers, with no tenant-specific behaviour. Nothing is
stored or logged, so there is no retention or residency impact.

## Security
- Inspection runs before the provider call; a denial makes zero provider calls.
- The IBAN, or any part of it, must never be logged or returned. The denial body contains exactly
  `decision` and `rule_id`.
- The rule keeps no prompt or match in memory after the check.
- IBAN-like test fixtures are built from parts where `docs/knowledge/conventions.md` requires it.

## Non-functional requirements
- The rule must not hang on very large input: checking a 1 MB prompt of letters, digits and
  spaces takes under 2 seconds in the test environment.
- No other latency, scale or cost target.

## Stack
Unchanged, see `docs/knowledge/architecture.md`. The checksum is implemented in plain Python; no new library.

## Acceptance criteria
- **AC-1**: Valid IBANs without spaces (`DE…`, `GB…`, `FR…`, `NL…` examples above) are each denied with 403 and `pii.iban`.
- **AC-2**: Short codes that only look like the start of an IBAN (`Order AB12 shipped`, `Ref DE89 confirmed`, `Gate GB82 is open`) are allowed and reach the provider.
- **AC-3**: Valid IBANs written in groups of four with single spaces are denied with `pii.iban`, including one with a short last group and one followed by another group of four (`BE68 5390 0754 7034 2026 rent`).
- **AC-4**: An IBAN that fails the checksum (`DE89370400440532013001`) is allowed.
- **AC-5**: A denial makes zero provider calls, and its body contains exactly `decision` and `rule_id`, with no part of the IBAN.
- **AC-6**: An IBAN touching punctuation is denied; one directly preceded by a letter or digit is allowed.
- **AC-7**: IBANs with irregular grouping, more than one space between groups, or in lowercase are allowed.
- **AC-8**: A prompt with a checksum-invalid IBAN followed by a valid one is denied with `pii.iban`.
- **AC-9**: A prompt with an IBAN plus an AWS key, a phone number, an email address or a card number returns that other rule's ID.
- **AC-10**: The rule checks a 1 MB prompt of letters, digits and spaces in under 2 seconds.

## Out of scope
- Masking IBANs instead of denying the prompt.
- Scanning provider responses.
- Country-specific IBAN lengths and formats; any length from 15 to 34 is accepted.
- Lowercase IBANs, and separators other than a single space.
- National account numbers that are not IBANs (for example UK sort code plus account number).
- Checking that an account exists.

## Assumptions
- **A-1 (accepted risk)**: Mistyped IBANs fail the checksum and are allowed. Why: the checksum removes almost all false matches, which matters because short letter-digit codes are common.
- **A-2 (accepted risk)**: Lowercase IBANs are allowed. Why: banks print IBANs in uppercase, and matching lowercase would add false matches.
- **A-3 (accepted risk)**: IBANs with irregular spacing are allowed. Why: joining any letters and digits across spaces would create false matches in ordinary text.
- **A-4**: The 2-second limit is a loose guard against runaway matching, not a product latency target.
- **A-5**: Priority 230 is free (in use: 100, 200, 210, 220).

## Open questions
None.
