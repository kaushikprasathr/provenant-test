# Conventions

- Rule IDs: `<category>.<name>`, e.g. `secret.aws_access_key`, `pii.phone_number`.
- Priority: secrets before PII. Add new rules at the right priority, not just at the end.
- Test fixtures that look like secrets are built from parts (e.g. `"AKIA" + "..."`)
  so secret scanners don't flag the source.
- Deny bodies contain exactly `decision` and `rule_id`. Nothing from the prompt.
