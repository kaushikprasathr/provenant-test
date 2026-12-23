---
id: 2026-12-23-block-us-ssn
title: Block prompts containing a US Social Security number
version: 1
status: ready
author: kaushikprasathr
builds_on: [none]
modules: [policy]
---

# Block prompts containing a US Social Security number

## Product intent
Stop US Social Security numbers (SSNs) from reaching the model provider. A prompt with an SSN is denied before forwarding, so the number never leaves the gateway.

## Users & roles
API callers: a prompt with an SSN gets a 403 and the rule ID. Engineers: see the rule in the rules list. No other roles change.

## Modules
policy: one new rule module. No other module changes.

## Requirements
- New rule `pii.us_ssn`, priority 250.
- An SSN is 3 digits, 2 digits and 4 digits, written with dashes (`123-45-6789`) or with single spaces (`123 45 6789`).
- No ASCII letter or digit directly before or after the number.
- Denied prompts return 403 with body exactly `{"decision": "deny", "rule_id": "pii.us_ssn"}` and make no provider call.
- Other digit groups are allowed, for example `Order 1234-56-789 shipped`.

## Tenancy & data
No data is stored. The rule keeps no state.

## Security
Never log or return the SSN or the prompt. Keep no copy of the prompt in memory.

## Non-functional requirements
No change.

## Stack
Unchanged: plain Python `re`, see docs/knowledge/architecture.md.

## Acceptance criteria
- **AC-1**: `my SSN is 123-45-6789` is denied with `pii.us_ssn` and makes no provider call.
- **AC-2**: `Order 1234-56-789 shipped` is allowed.
- **AC-3**: `SSN 123 45 6789 please` is denied with `pii.us_ssn`.

## Out of scope
Checking whether an SSN was really issued (area numbers 000, 666, 900–999). Other countries' ID numbers.

## Assumptions
- A-1: Priority 250 is free (rules use 100–240).

## Open questions
None.
