---
id: 2026-12-23-reject-lone-surrogates
title: Reject prompts containing a lone surrogate before the provider is called
version: 1
status: ready
author: kaushikprasathr
builds_on: [2026-12-23-safe-validation-errors]
modules: [api]
---

# Reject prompts containing a lone surrogate before the provider is called

## Product intent
A surrogate is half of a two-part Unicode character (code points U+D800 to U+DFFF). On its own it is
not valid text and cannot be written as UTF-8. Today a `prompt` holding one passes the rules, reaches
the provider, and then causes a 500 when the reply is written. It can also split a secret so that the
rules miss it: an AWS key with a surrogate in the middle is forwarded.

Success: such a prompt gets the gateway's existing fixed validation error, and the provider is never
called. Every other request behaves exactly as before.

## Users & roles
- API caller: gets the fixed 422 body instead of a 500 for a prompt that is not valid text.
- No other role is affected.

## Modules
- api: one extra validation check on the `prompt` field. No policy rule is added or changed, so there
  is no new rule ID or priority.

## Requirements
**Behaviour**
- If the parsed `prompt` string contains any code point from U+D800 to U+DFFF, the request fails
  validation: HTTP 422 with exactly `{"error": "invalid_request"}`, from the existing handler in
  `app/errors.py`.
- A valid escaped pair such as `\ud83d\ude00` is joined into one character by the JSON parser, so it
  is not a lone surrogate and stays allowed.
- The check runs before the rules. A prompt with both an intact secret and a lone surrogate
  returns 422, not 403.
- A rejected request makes zero provider calls.
- The prompt is rejected, never repaired: no character is removed or replaced.

**Examples: 422 with the fixed body** (JSON escapes unless marked as bytes)

| `prompt` contains | Today |
|---|---|
| `hi \ud800 x` (lone high surrogate) | 500, provider called |
| `hi \udc00 x` (lone low surrogate) | 500, provider called |
| `\ude00\ud83d` (pair in the wrong order) | 500, provider called |
| An AWS key split by `\ud800` | 500, provider called |
| An intact AWS key, then `\ud800` | 403, provider not called |
| Raw bytes `ED A0 80` or `ED BF BF` | 500, provider called |
| Raw bytes `ED A0 BD ED B8 80` (two raw surrogates; not joined into an emoji) | 500, provider called |

**Invalid bytes in a body sent as `application/json`**

Raw surrogate bytes (`ED A0 80` to `ED BF BF`) are technically not valid UTF-8, but Python's JSON
parser accepts them. This brief therefore narrows AC-11 of `2026-12-23-safe-validation-errors`, which
says a JSON body that is not valid UTF-8 returns 400:

| Invalid bytes | Result |
|---|---|
| Raw surrogate bytes in `prompt`, rest of the body valid | 422 with the fixed body (changed) |
| Any other invalid bytes in a UTF-8 body, e.g. `FF`, `C0 80`, or a cut-off `ED A0` | 400 with `{"detail": "There was an error parsing the body"}` (unchanged) |
| Raw surrogate bytes and `FF` in the same UTF-8 body | 400 with that same body (unchanged; parsing fails first) |

The JSON parser also detects and reads UTF-16 and UTF-32 bodies. That stays as it is today: they are
not rejected for their encoding, and only the surrogate check on the parsed `prompt` applies. Do not
add a UTF-8 check on the body.

**Examples: unchanged, 200 allow**

| Request | Why |
|---|---|
| `{"prompt": "\ud83d\ude00"}`, or the emoji sent as UTF-8 | a complete character |
| A prompt with `\u0000`, `\uffff`, `\ud7ff` or `\ue000` | not surrogates |
| `{"prompt": "\\ud800"}` | the literal typed text `\ud800`, not a surrogate |
| `{"prompt": "hi", "x": "\ud800"}`, or raw `ED A0 80` in `x` | extra fields are ignored and never reach the provider |

**Files**
- `app/main.py` (a shared file) changes only to add the check to the `prompt` field of `PromptIn`.
- `docs/knowledge/architecture.md` (a shared file) gets a short note on the check, its place before the
  rules, and the 422/400 split for invalid bytes.
- Add `docs/features/2026-12-23-reject-lone-surrogates.md`.

## Tenancy & data
No change: the behaviour is the same for all callers. Nothing is stored or logged, so there is no
retention or residency impact.

## Security
- Nothing from the rejected prompt is returned or logged, including the position of the bad character.
- Any error text raised by the check is constant and never includes the prompt.
- Decision 0001 still holds: a rejected prompt makes zero provider calls.
- Secret-like test fixtures are fake and built from parts, following `docs/knowledge/conventions.md`.

## Non-functional requirements
The check takes linear time. A 1 MB prompt is checked in under 2 s, the same loose guard as earlier
briefs.

## Stack
Unchanged, see `docs/knowledge/architecture.md`. No new library.

## Acceptance criteria
- **AC-1**: A prompt with a lone high surrogate, a lone low surrogate or a pair in the wrong order, sent as JSON escapes, returns 422 with exactly `{"error": "invalid_request"}`. This holds at the start, middle and end of the prompt.
- **AC-2**: A prompt holding raw bytes `ED A0 80`, `ED BF BF` or `ED A0 BD ED B8 80`, in an otherwise valid `application/json` body, returns 422 with exactly the fixed body. So does a UTF-16 and a UTF-32 `application/json` body whose `prompt` holds a lone surrogate.
- **AC-3**: A prompt holding an intact AWS key and a lone surrogate, and one holding an AWS key split by a lone surrogate, each return 422 with exactly the fixed body.
- **AC-4**: For every rejected request in AC-1 to AC-3, the provider is not called, and no text from the prompt appears in the response body or headers.
- **AC-5**: For every rejected request in AC-1 to AC-3, the application's own code emits no log records containing any part of the prompt. Log lines from the test client (`httpx`) do not count.
- **AC-6**: A UTF-8 `application/json` body with `FF`, `C0 80` or a cut-off `ED A0` inside `prompt`, or with both `ED A0 80` and `FF`, returns 400 with exactly `{"detail": "There was an error parsing the body"}` and makes no provider call.
- **AC-7**: Prompts holding an emoji (as an escaped pair and as UTF-8), `\u0000`, `\uffff`, `\ud7ff`, `\ue000` or the literal text `\ud800` return 200 and call the provider once each. So do a UTF-16 and a UTF-32 `application/json` body whose `prompt` holds harmless text and an emoji.
- **AC-8**: A harmless prompt with a lone surrogate only in an extra field, as a JSON escape or as raw bytes, returns 200 and calls the provider once.
- **AC-9**: For generated prompts of any code points, sent as JSON escapes, the response is 422 if the string the JSON parser produces contains a surrogate, and otherwise 200 or 403. It is never 500.
- **AC-10**: A 1 MB prompt with a lone surrogate as its last character returns 422 in under 2 s.
- **AC-11**: All existing tests pass unchanged.

## Out of scope
- Surrogates in the provider's reply.
- Logging, counting or alerting on rejected prompts.
- Other ways of splitting or hiding a secret, such as zero-width characters.
- Repairing or normalising prompts.
- Checking extra fields.
- Changing the 400, 403 or 422 bodies, or any rule.

## Assumptions
- **A-1 (accepted trade-off)**: A prompt with both a secret and a lone surrogate no longer reports the
  rule ID. Why: checking the text first means rules only see valid text, and the provider still gets
  zero calls.
- **A-2**: No current caller depends on the 500, or on the 403 for a prompt that also holds a lone
  surrogate. Why: this is a miniature gateway with no known external callers.
- **A-3**: The 422/400 split for invalid bytes relies on how Python's JSON parser treats raw surrogate
  bytes. Why: this was confirmed against the current app, and AC-2 and AC-6 will catch a change.
- **A-4**: The small edits to `app/main.py` and `docs/knowledge/architecture.md` are allowed. Why: the
  request model lives in the first, and later runs need to know the contract.
- **A-5**: No decision record is needed. Why: this applies decision 0001 and the existing 422 contract.

## Open questions
None.
