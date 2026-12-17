# Conventions

- Rule IDs: `<category>.<name>`, e.g. `secret.aws_access_key`, `pii.phone_number`.
- Priority bands (lower runs first): secrets 100–199, PII 200–299. Leave gaps (e.g. 210, 220).
  Priorities in use: 100 `secret.aws_access_key`, 110 `secret.github_token`, 200 `pii.phone_number`, 210 `pii.email_address`, 220 `pii.credit_card`, 230 `pii.iban`.
- Test fixtures that look like secrets are built from parts (e.g. `"AKIA" + "..."`)
  so secret scanners don't flag the source.
- Deny bodies contain exactly `decision` and `rule_id`. Nothing from the prompt.
- New briefs: `briefs/YYYY-MM-DD-<short-name>.md`. The date plus a name avoids two
  people picking the same number. (001–003 keep their old names.)
- Briefs follow `briefs/TEMPLATE.md` (fields from Deb's briefing). Write them with the
  `/new-brief` Claude Code skill. CI runs `scripts/check_briefs.py`: every section filled,
  numbered acceptance criteria, `status: ready`, no open questions.
