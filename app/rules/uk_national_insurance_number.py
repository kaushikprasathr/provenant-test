"""Brief 2026-12-18-block-uk-nino: deny prompts containing a UK National Insurance number."""
import re

RULE_ID = "pii.uk_national_insurance_number"
PRIORITY = 240
EXAMPLES = [
    "my NI number is " + "AB" + "123456" + "C",
    "my NI number is " + "CE" + " 10 37 59 " + "A",
]

_BEFORE = r"(?<![A-Za-z0-9])"
_AFTER = r"(?![A-Za-z0-9])"
_PREFIX = r"(?!BG|GB|NK|KN|TN|NT|ZZ)[ABCEGHJKLMNOPRSTWXYZ][ABCEGHJKLMNPRSTWXYZ]"
_UNSPACED = re.compile(rf"{_BEFORE}{_PREFIX}[0-9]{{6}}[A-D]{_AFTER}", re.ASCII)
_PAIRED = re.compile(
    rf"{_BEFORE}{_PREFIX} [0-9]{{2}} [0-9]{{2}} [0-9]{{2}} [A-D]{_AFTER}", re.ASCII
)


def matches(prompt: str) -> bool:
    return bool(_UNSPACED.search(prompt) or _PAIRED.search(prompt))
