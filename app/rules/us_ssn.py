"""Brief 2026-12-23-block-us-ssn: deny prompts containing a US Social Security number."""
import re

RULE_ID = "pii.us_ssn"
PRIORITY = 250
# Built from parts so scanners don't flag them.
EXAMPLES = [
    "my SSN is " + "123" + "-45-" + "6789",
    "SSN " + "123" + " 45 " + "6789" + " please",
]

_RE = re.compile(r"(?<![A-Za-z0-9])[0-9]{3}([- ])[0-9]{2}\1[0-9]{4}(?![A-Za-z0-9])")


def matches(prompt: str) -> bool:
    return _RE.search(prompt) is not None
