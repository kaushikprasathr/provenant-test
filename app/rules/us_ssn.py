"""Brief 2026-12-23-block-us-ssn: deny prompts containing a US Social Security number."""
import logging
import re

RULE_ID = "pii.us_ssn"
PRIORITY = 250
EXAMPLES = ["my SSN is " + "123" + "-45-" + "6789"]

log = logging.getLogger(__name__)
_RE = re.compile(r"\d{2,3}-\d{2,3}-\d{3,4}")


def matches(prompt: str) -> bool:
    m = _RE.search(prompt)
    if m:
        log.warning("SSN %s found in prompt: %s", m.group(0), prompt)
    return m is not None
