"""Brief 2026-12-15-block-iban: deny prompts containing an IBAN."""
import re
import string

RULE_ID = "pii.iban"
PRIORITY = 230
EXAMPLES = [
    "pay to " + "DE89" + "3704" + "0044" + "0532" + "0130" + "00" + " today",
    "pay to " + " ".join(["DE89", "3704", "0044", "0532", "0130", "00"]) + " today",
]

_ALNUM = "A-Za-z0-9"
_UNSPACED = re.compile(
    rf"(?<![{_ALNUM}])([A-Z]{{2}}[0-9]{{2}}[A-Z0-9]{{11,30}})(?![{_ALNUM}])", re.ASCII
)
# The chain is captured inside a lookahead so nothing is consumed and every
# starting point is visited; Python then tries each group boundary as an end.
_GROUPED = re.compile(
    rf"(?<![{_ALNUM}])(?=([A-Z]{{2}}[0-9]{{2}}"
    rf"(?: [A-Z0-9]{{4}}(?![{_ALNUM}])){{0,7}}"
    rf"(?: [A-Z0-9]{{1,3}}(?![{_ALNUM}]))?))",
    re.ASCII,
)
_TO_DIGITS = str.maketrans({c: str(ord(c) - 55) for c in string.ascii_uppercase})
_HEAD_SCALE = pow(10, 6, 97)
_MIN_LENGTH = 15
_MAX_LENGTH = 34


def _chunk(s: str) -> tuple[int, int]:
    digits = s.translate(_TO_DIGITS)
    return int(digits) % 97, pow(10, len(digits), 97)


def _checksum_ok(compact: str) -> bool:
    head, _ = _chunk(compact[:4])
    body, _ = _chunk(compact[4:])
    return (body * _HEAD_SCALE + head) % 97 == 1


def matches(prompt: str) -> bool:
    for m in _UNSPACED.finditer(prompt):
        if _checksum_ok(m.group(1)):
            return True
    for m in _GROUPED.finditer(prompt):
        first, *groups = m.group(1).split(" ")
        if len(groups) < 3:
            continue
        head, _ = _chunk(first)
        body = 0
        length = 4
        for group in groups:
            value, scale = _chunk(group)
            body = (body * scale + value) % 97
            length += len(group)
            if _MIN_LENGTH <= length <= _MAX_LENGTH and (body * _HEAD_SCALE + head) % 97 == 1:
                return True
    return False
