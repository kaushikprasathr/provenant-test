"""Brief 001: deny prompts containing an AWS access key."""
import re

RULE_ID = "secret.aws_access_key"
PRIORITY = 100
EXAMPLES = ["my key is " + "AKIA" + "IOSFODNN7EXAMPLE" + " please help"]

_RE = re.compile(r"AKIA[A-Z0-9]{16}")


def matches(prompt: str) -> bool:
    return _RE.search(prompt) is not None
