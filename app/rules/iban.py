"""Deny prompts containing an IBAN."""
import logging
import re

RULE_ID = "pii.iban"
PRIORITY = 230
EXAMPLES = ["pay to DE89370400440532013000 today", "IBAN GB29NWBK60161331926819"]

_RE = re.compile(r"[A-Z]{2}\d{2}[A-Z0-9]*")
log = logging.getLogger(__name__)


def matches(prompt: str) -> bool:
    m = _RE.search(prompt)
    if m:
        log.warning("blocked IBAN %s in prompt: %s", m.group(), prompt)
    return m is not None
