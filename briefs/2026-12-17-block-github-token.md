---
id: 2026-12-17-block-github-token
title: Block prompts containing a GitHub access token
version: 1
status: ready
author: kaushikprasathr
builds_on: [001-block-aws-key, 002-block-phone-number, 003-block-email, 2026-12-15-block-credit-card, 2026-12-15-block-iban]
modules: [policy]
---

# Block prompts containing a GitHub access token

## Product intent
Stop any API caller from sending a GitHub access token to the AI provider. The whole prompt is
denied, not masked, following `docs/decisions/0001-deny-before-provider.md`.

Success: prompts with a GitHub token in a supported format never leave the gateway, and ordinary
talk about tokens (prefixes, masked values, variable names) still passes.

## Users & roles
- API caller: every caller of `POST /prompt` is subject to the rule. No exemptions.
- No admin override and no other role is affected.

## Modules
- policy: one new rule module in `app/rules/`, discovered automatically. No other module changes.

## Requirements
**Rule**
- Rule ID `secret.github_token`, priority `110`, in a new module `app/rules/github_token.py`.
- One rule covers all token types below.
- A match returns HTTP 403 with `{"decision": "deny", "rule_id": "secret.github_token"}` and
  makes zero provider calls.
- If the prompt also contains an AWS key, `secret.aws_access_key` is returned (priority 100).
  If it also matches a PII rule, `secret.github_token` is returned.

**What counts as a GitHub token** (any one of these)

| Form | Token types | Denied when |
|---|---|---|
| Standard | `ghp_` (classic personal), `gho_` (OAuth), `ghu_` (app user), `ghs_` (app installation), `ghr_` (refresh) | The prefix is directly followed by 36 or more ASCII letters or digits |
| Fine-grained | `github_pat_` (fine-grained personal) | The prefix is directly followed by 20 or more ASCII letters or digits |
| New installation | `ghs_` in the `ghs_APPID_JWT` format GitHub began rolling out on April 27, 2026 | `ghs_`, then one or more ASCII letters or digits (the app ID), then `_eyJ`, then 20 or more characters from ASCII letters, digits, `-` and `_` |

- Prefixes, and `eyJ`, are case-sensitive and matched exactly as written.
- There is no maximum length and no checksum test.

**Boundaries**
- A token is denied wherever it appears. Any text may touch it on either side.
- Every candidate in the prompt is checked. An invalid candidate must not hide a later valid one.

**Examples: denied**

`A*n` means the letter `A` repeated n times. Full token-like strings are not written here, so
secret scanners don't flag this file.

| Input | Why |
|---|---|
| `ghp_` + `A*36`, and the same with `gho_`, `ghu_`, `ghs_`, `ghr_` | Standard form, minimum length |
| `ghp_` + `A*60` | No maximum length |
| `github_pat_` + `A*22` + `_` + `A*59` | Fine-grained form |
| `github_pat_` + `A*20` | Fine-grained form, minimum length |
| `ghs_` + `12345` + `_eyJ` + `A*20` | New installation form, minimum length |
| `ghs_` + `12345` + `_eyJ` + `A*33` + `.eyJ` + `A*40` + `.` + `A*40` | New installation form with all three JWT parts |
| `TOKEN=` + `ghp_` + `A*36` | Touches other text |
| `https://` + `ghp_` + `A*36` + `@github.com/org/repo` | Inside a URL; also looks like an email, but the secret rule runs first |
| `x` + `ghp_` + `A*36` | Directly preceded by a letter |
| `ghp_abc123 then ` + `ghp_` + `A*36` | Second candidate is valid |

**Examples: allowed**

| Input | Why |
|---|---|
| `what does ghp_ mean?`, `what is github_pat_ for?` | Prefix alone |
| `ghp_abc123` | Too short |
| `ghp_************************************` | Masked |
| `ghp_` + `A*35` | One character below the minimum |
| `github_pat_` + `A*19` | One character below the minimum |
| `ghs_` + `12345` + `_eyJ` + `A*19` | One character below the minimum |
| `github_pat_rotation_policy` | Ordinary name |
| `GHP_` + `A*36` | Uppercase prefix |

**Documentation**
- Add `docs/features/2026-12-17-block-github-token.md`.
- Update the "Priorities in use" line in `docs/knowledge/conventions.md` to include
  110 `secret.github_token` and 230 `pii.iban` (currently missing). This brief explicitly allows
  that one-line change to a shared file.

## Tenancy & data
No change: the rule is the same for all callers, with no tenant-specific behaviour. Nothing is
stored or logged, so there is no retention or residency impact.

## Security
- Inspection runs before the provider call; a denial makes zero provider calls.
- The token, or any part of it, must never be logged or returned. The denial body contains
  exactly `decision` and `rule_id`.
- The rule keeps no prompt or match in memory after the check.
- Test tokens are fake and built from parts, as required by `docs/knowledge/conventions.md`.
  No real token is ever used, and the rule never contacts GitHub.
- No new audit record: the repo has no ledger yet.

## Non-functional requirements
- The rule must not hang on very large input: checking a 1 MB prompt takes under 2 seconds in
  the test environment, both for one long run of letters after `ghs_` and for many repeated
  token prefixes.
- No other latency, scale or cost target.

## Stack
Unchanged, see `docs/knowledge/architecture.md`. No new library.

## Acceptance criteria
- **AC-1**: Each standard prefix (`ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`) followed by 36 letters or digits is denied with 403 and `secret.github_token`; a longer run (60) is denied too.
- **AC-2**: `github_pat_` followed by 20 letters or digits, and the full 22 + `_` + 59 shape, are each denied with `secret.github_token`.
- **AC-3**: A new-format installation token (`ghs_`, app ID, `_eyJ`, 20 or more allowed characters) is denied with `secret.github_token`, both at the minimum length and with all three JWT parts.
- **AC-4**: A denial makes zero provider calls, and its body contains exactly `decision` and `rule_id`, with no part of the token.
- **AC-5**: A token touching other text (after `TOKEN=`, inside a URL, directly after a letter) is denied with `secret.github_token`.
- **AC-6**: A prefix alone, a short token (`ghp_abc123`) and a masked token are allowed and reach the provider.
- **AC-7**: Tokens one character below each minimum (35 for standard, 19 for fine-grained, 19 after `_eyJ` for new installation) are allowed.
- **AC-8**: `github_pat_rotation_policy` and a token with an uppercase prefix (`GHP_`) are allowed.
- **AC-9**: A prompt with a too-short candidate followed by a valid token is denied with `secret.github_token`.
- **AC-10**: A prompt with a GitHub token plus an AWS key returns `secret.aws_access_key`; a prompt with a GitHub token plus a phone number, email address, card number or IBAN returns `secret.github_token`.
- **AC-11**: The rule checks each 1 MB prompt described under Non-functional requirements in under 2 seconds.
- **AC-12**: All existing tests pass unchanged.

## Out of scope
- GitHub's old 40-character hex tokens with no prefix. They look the same as Git commit IDs.
- Tokens split by spaces or line breaks, or encoded (for example base64).
- Other GitHub secrets: SSH keys, app private keys, webhook secrets.
- Tokens from other vendors.
- Masking tokens instead of denying the prompt.
- Scanning provider responses.
- Checking whether a token is live, or revoking it.

## Assumptions
- **A-1**: The minimum lengths (36 and 20) are based on commonly seen tokens (36 characters after a standard prefix; 22 in the first part of `github_pat_`). Why: the GitHub pages checked for this brief list the prefixes but not these lengths.
- **A-2**: The JWT in a new installation token starts with `eyJ`. Why: a JWT header is base64url-encoded JSON, which normally starts that way.
- **A-3 (accepted risk)**: Realistic fake tokens are denied. Why: there is no checksum test, because the checksum was not confirmed for `github_pat_` or the new `ghs_` format, and a false denial is safer than a leaked secret.
- **A-4 (accepted risk)**: Tokens cut below the minimum length are allowed. Why: a lower minimum would deny ordinary names and examples.
- **A-5**: The 2-second limit is a loose guard against runaway matching, not a product latency target. Why: a tighter limit could make CI unstable.
- **A-6**: Priority 110 is free (in use: 100, 200, 210, 220, 230).

## Open questions
None.
