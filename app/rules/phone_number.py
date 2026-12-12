"""Brief 002: deny prompts containing a phone number (listed formats only)."""
import re

RULE_ID = "pii.phone_number"
PRIORITY = 200
EXAMPLES = ["call me at +1 555 123 4567 please", "call +15551234567", "call 555-123-4567"]

_RE = re.compile(r"(?<!\d)(?:\+1 \d{3} \d{3} \d{4}|\+1\d{10}|\d{3}-\d{3}-\d{4})(?!\d)")


def matches(prompt: str) -> bool:
    return _RE.search(prompt) is not None
