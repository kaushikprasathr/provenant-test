# 001: Block AWS access keys

- Rule: `secret.aws_access_key`, regex `AKIA[A-Z0-9]{16}`, anywhere in the prompt.
- Files: `app/rules.py`, `app/main.py`. Tests: `tests/test_prompt.py`.
- Near-misses (15 chars, lowercase) are allowed.
- Built by factory run `20261212-150010-3e1d` (local spike).
