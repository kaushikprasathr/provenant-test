---
id: {{YYYY-MM-DD-short-name, same as the file name}}
title: {{one line}}
version: 1
status: ready
author: {{GitHub login of the founder}}
builds_on: [{{only features this one needs in order to work (their docs/features IDs), or none}}]
modules: [{{policy | ledger | identity | tenancy | inventory | audit | settings | api | observability}}]
---

# {{title}}

<!-- Structured brief. Fields follow Deb's briefing (section 3.2). Every section is required.
     If a section is unaffected, say so explicitly, e.g. "No change: same as docs/knowledge/architecture.md".
     Replace every {{...}} placeholder. CI (scripts/check_briefs.py) rejects missing sections or placeholders. -->

## Product intent
{{What this adds and why. What success looks like for the user.}}

## Users & roles
{{Who is affected (admin, engineer, approver, auditor, API caller...) and what each can do.}}

## Modules
{{Which modules this touches and how. Must match `modules` above.}}

## Requirements
{{Exact behaviour, with concrete examples of input -> result. Include rule ID and priority for a new rule.}}

## Tenancy & data
{{Tenant isolation, what data is stored or logged, retention, residency.}}

## Security
{{Controls, what must never be logged or returned, audit needs.}}

## Non-functional requirements
{{Latency, scale, cost limits. "No change" is fine if none.}}

## Stack
{{Default: unchanged, see docs/knowledge/architecture.md. Any new library or service needs a decision record.}}

## Acceptance criteria
<!-- Each line: - **AC-n**: a testable "done" statement. Tests are named test_acN_... so criteria trace to tests. -->
- **AC-1**: {{testable statement}}

## Out of scope
{{Explicit non-goals.}}

## Assumptions
{{Labelled assumptions made while writing the brief, each with why. "None." if none.}}

## Open questions
None.
