---
id: 2026-12-15-block-credit-card
title: Block prompts containing a credit card number
version: 1
status: ready
author: kaushikprasathr
builds_on: [001-block-aws-key, 002-block-phone-number, 003-block-email]
modules: [policy]
---

# Block prompts containing a credit card number

## Product intent
Stop any API caller from sending a full payment card number to the AI provider. The whole
prompt is denied, not masked, following `docs/decisions/0001-deny-before-provider.md`.

Success: prompts with a card number in a supported format never leave the gateway, and
most ordinary long numbers (order IDs, timestamps) still pass.

## Users & roles
- API caller: every caller of `POST /prompt` is subject to the rule. No exemptions.
- No admin override and no other role is affected.

## Modules
- policy: one new rule module in `app/rules/`, discovered automatically. No other module changes.

## Requirements
**Rule**
- Rule ID `pii.credit_card`, priority `220`, in a new module `app/rules/credit_card.py`.
- A match returns HTTP 403 with `{"decision": "deny", "rule_id": "pii.credit_card"}` and makes
  zero provider calls.
- If the prompt also matches an existing rule (AWS key, phone number, email), that rule's ID is
  returned, because it has a lower priority number.

**What counts as a card number** (all must hold)
- 13 to 19 ASCII digits, ignoring supported separators.
- The first digit is 2, 3, 4, 5 or 6. Any brand; no brand-specific prefix list.
- The digits pass the Luhn checksum.
- It is written in one of these forms:
  - No separators, any length from 13 to 19.
  - Grouped as 4-4-4-4, 4-6-5, 4-6-4 or 4-4-4-4-3, with one single space or one single dash
    between groups, and the same separator throughout.

**Boundaries**
- The number must not be directly preceded or followed by another digit, so part of a longer
  digit run never matches.
- It must not be the decimal part of a number (directly preceded by a digit and a dot).
- Touching letters or other punctuation does not prevent a match.
- Every candidate in the prompt is checked. An invalid candidate must not hide a later valid one.

**Examples: denied**

| Input | Why |
|---|---|
| `4222222222222` | 13 digits |
| `30569309025904` | 14 digits |
| `378282246310005` | 15 digits |
| `4111111111111111` | 16 digits |
| `6205500000000000004` | 19 digits |
| `4111 1111 1111 1111`, `4111-1111-1111-1111` | 4-4-4-4 |
| `3782 822463 10005`, `3782-822463-10005` | 4-6-5 |
| `3056 930902 5904`, `3056-930902-5904` | 4-6-4 |
| `6205 5000 0000 0000 004`, `6205-5000-0000-0000-004` | 4-4-4-4-3 |
| `card:4111111111111111.` and `card4111111111111111x` | Touches punctuation or letters |
| `4111 1111 1111 1111 12/27 123` | Followed by expiry and CVV |
| `4111111111111112 then 4111111111111111` | Second candidate is valid |

**Examples: allowed**

| Input | Why |
|---|---|
| `4111111111111112` | Fails Luhn |
| `1765756800006` | Passes Luhn but starts with 1 (a millisecond timestamp) |
| `4111 1111-1111 1111` | Mixed separators |
| `41 11 11 11 11 11 11 11` | Unlisted grouping |
| `41111111111111110000` | Longer than 19 digits |
| `0.4111111111111111` | Decimal part of a number |
| `card ending in 1111`, `**** **** **** 1111` | Partial or masked card |

**Documentation**
- Add `docs/features/2026-12-15-block-credit-card.md`.
- Update the "Priorities in use" line in `docs/knowledge/conventions.md` to include
  210 `pii.email_address` (currently missing) and 220 `pii.credit_card`. This brief explicitly
  allows that one-line change to a shared file.

## Tenancy & data
No change: the rule is the same for all callers, with no tenant-specific behaviour. Nothing is
stored or logged, so there is no retention or residency impact.

## Security
- Inspection runs before the provider call; a denial makes zero provider calls.
- The card number, or any part of it, must never be logged or returned. The denial body contains
  exactly `decision` and `rule_id`.
- Well-known test card numbers are denied too. There is no bypass list.
- Card-like test fixtures are built from parts, as required by `docs/knowledge/conventions.md`.
- No new audit record: the repo has no ledger yet.

## Non-functional requirements
- The rule must not hang on very large input: checking a 1 MB digit-heavy prompt takes under
  2 seconds in the test environment.
- No other latency, scale or cost target.

## Stack
Unchanged, see `docs/knowledge/architecture.md`. Luhn is implemented in plain Python; no new library.

## Acceptance criteria
- **AC-1**: Unseparated valid card numbers of 13, 14, 15, 16 and 19 digits are each denied with 403 and `pii.credit_card`.
- **AC-2**: Each grouped layout (4-4-4-4, 4-6-5, 4-6-4, 4-4-4-4-3) is denied with `pii.credit_card`, both with single spaces and with single dashes.
- **AC-3**: A denial makes zero provider calls, and its body contains exactly `decision` and `rule_id`, with no part of the card number.
- **AC-4**: A card-length number that fails Luhn (`4111111111111112`) is allowed and reaches the provider.
- **AC-5**: A Luhn-valid 13-digit number starting with 1 (`1765756800006`) is allowed.
- **AC-6**: A card number with mixed separators or an unlisted grouping is allowed.
- **AC-7**: A card number touching letters or punctuation, or followed by an expiry date and CVV, is denied with `pii.credit_card`.
- **AC-8**: A digit run longer than 19 digits, and a card-like decimal part (`0.4111111111111111`), are allowed.
- **AC-9**: Partial and masked card numbers (`ending in 1111`, `**** **** **** 1111`) are allowed.
- **AC-10**: A prompt with a Luhn-invalid number followed by a valid card number is denied with `pii.credit_card`.
- **AC-11**: A prompt with a card number plus an AWS key, a phone number or an email address returns `secret.aws_access_key`, `pii.phone_number` or `pii.email_address` respectively.
- **AC-12**: The rule checks a 1 MB digit-heavy prompt in under 2 seconds.
- **AC-13**: All existing tests pass unchanged.

## Out of scope
- Masking or redacting card numbers instead of denying the prompt.
- Scanning provider responses.
- Checking that a card is real, active or issued.
- Standalone CVVs or expiry dates.
- Bank account numbers and IBANs.
- Non-ASCII digits, and separators other than a single space or a single dash.
- Card numbers starting outside 2-6, such as UATP airline cards.
- Any claim of PCI DSS compliance.

## Assumptions
- **A-1 (accepted risk)**: Mistyped card numbers fail Luhn and are allowed. Why: Luhn removes about 9 in 10 false matches.
- **A-2 (accepted risk)**: Some non-card identifiers are denied by chance, such as device IMEIs starting with 35. Why: the founder chose any brand over a brand prefix list.
- **A-3 (accepted risk)**: Cards in unlisted groupings or with mixed separators are allowed. Why: joining any digits would turn lists of numbers into false card matches.
- **A-4**: The 2-second limit is a loose guard against runaway matching, not a product latency target. Why: a tighter limit could make CI unstable.

## Open questions
None.
