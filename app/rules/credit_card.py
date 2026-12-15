"""Brief 2026-12-15-block-credit-card: deny prompts containing a payment card number."""
import re

RULE_ID = "pii.credit_card"
PRIORITY = 220
EXAMPLES = [
    "pay with card " + "4111" + "1111" * 3,
    "card " + "-".join(["4111"] + ["1111"] * 3) + " please",
]

_START = r"(?<!\d)(?<!\d\.)"
_GROUPINGS = ((4, 4, 4, 4), (4, 6, 5), (4, 6, 4), (4, 4, 4, 4, 3))
_LUHN_DOUBLED = (0, 2, 4, 6, 8, 1, 3, 5, 7, 9)


def _grouped(sizes: tuple[int, ...]) -> str:
    first, *rest = sizes
    return rf"[2-6]\d{{{first - 1}}}([ -])" + r"\2".join(rf"\d{{{n}}}" for n in rest)


# The candidate is captured inside a lookahead so nothing is consumed and
# overlapping candidates are all visited.
_PATTERNS = [
    re.compile(_START + rf"(?=({body})(?!\d))", re.ASCII)
    for body in (r"[2-6]\d{12,18}", *(_grouped(g) for g in _GROUPINGS))
]


def _luhn_ok(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        total += _LUHN_DOUBLED[d] if i % 2 else d
    return total % 10 == 0


def matches(prompt: str) -> bool:
    for pattern in _PATTERNS:
        for m in pattern.finditer(prompt):
            if _luhn_ok(m.group(1).replace(" ", "").replace("-", "")):
                return True
    return False
