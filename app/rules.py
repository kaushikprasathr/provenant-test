"""Prompt inspection rules."""
import re

AWS_ACCESS_KEY_RE = re.compile(r"AKIA[A-Z0-9]{16}")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+1 \d{3} \d{3} \d{4}|\+1\d{10}|\d{3}-\d{3}-\d{4})(?!\d)"
)


def check_prompt(prompt: str) -> str | None:
    """Return the id of the first violated rule, or None if the prompt is clean.

    Rules are checked in priority order, secrets first.
    """
    if AWS_ACCESS_KEY_RE.search(prompt):
        return "secret.aws_access_key"
    if PHONE_RE.search(prompt):
        return "pii.phone_number"
    return None
