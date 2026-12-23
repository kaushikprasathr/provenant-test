# Reject prompts containing a lone surrogate

## What it does
A `prompt` containing any code point from U+D800 to U+DFFF returns `422 {"error": "invalid_request"}`.
This holds whether it arrives as a JSON escape, as raw bytes `ED A0 80` to `ED BF BF`, or in a
UTF-16 or UTF-32 body. The check runs before the rules, the provider is never called, and the
prompt is never repaired. A valid escaped pair such as `\ud83d\ude00` is joined by the JSON parser
into one character and stays allowed.

## Rules
No rule is added or changed, so there is no rule ID or priority. Nothing is logged, and the error
text is constant.

## Invalid bytes: 422 or 400
| Invalid bytes in a UTF-8 `application/json` body | Result |
|---|---|
| Raw surrogate bytes in `prompt`, rest of the body valid | 422 `{"error": "invalid_request"}` |
| Any other invalid bytes, e.g. `FF`, `C0 80`, a cut-off `ED A0` | 400 `{"detail": "There was an error parsing the body"}` |
| Raw surrogate bytes and `FF` together | 400, as above |

This narrows AC-11 of `2026-12-23-safe-validation-errors`, and fixes the 500 for lone surrogates
that its brief left out of scope. Extra fields are not checked.

## Files
- `app/main.py`: validator on `PromptIn.prompt`.
- `docs/knowledge/architecture.md`: note on the check.

## Tests
`tests/test_2026_12_23_reject_lone_surrogates.py` covers AC-1 to AC-11.

## Assumptions and limits
- A-1: a prompt with both a secret and a lone surrogate no longer reports the rule ID.
- A-2: no current caller depends on the old 500, or on the old 403 for such a prompt.
- A-3: the 422/400 split relies on how Python's JSON parser treats raw surrogate bytes.
- A-4: the small edits to `app/main.py` and `docs/knowledge/architecture.md` are allowed.
- A-5: no decision record is needed; this applies decision 0001 and the existing 422 contract.
- Out of scope: surrogates in the provider's reply, other ways of hiding a secret (such as
  zero-width characters), and normalising prompts.
