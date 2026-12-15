"""Brief 003: deny prompts containing an email address (common ASCII forms)."""
import re

RULE_ID = "pii.email_address"
PRIORITY = 210
EXAMPLES = ["email me at jane.doe@example.com", "write to a+tag@sub.example.org please"]

_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}"
)


def matches(prompt: str) -> bool:
    return _RE.search(prompt) is not None
