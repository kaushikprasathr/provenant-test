"""Brief 2026-12-17-block-github-token: deny prompts containing a GitHub access token."""
import re

RULE_ID = "secret.github_token"
PRIORITY = 110
EXAMPLES = [
    "my token is " + "ghp_" + "Ab" * 18,
    "pat " + "github_pat_" + "Cd" * 11 + "_" + "Ef" * 30,
    "install " + "ghs_" + "12345" + "_eyJ" + "Gh" * 12,
]

_RE = re.compile(
    # standard: ghp_ gho_ ghu_ ghs_ ghr_
    r"gh[pousr]_[A-Za-z0-9]{36}"
    # fine-grained personal
    r"|github_pat_[A-Za-z0-9]{20}"
    # new installation: ghs_APPID_JWT. Possessive: the app-ID class has no "_",
    # so it changes nothing, but rules out backtracking on long runs.
    r"|ghs_[A-Za-z0-9]++_eyJ[A-Za-z0-9_-]{20}"
)


def matches(prompt: str) -> bool:
    return _RE.search(prompt) is not None
