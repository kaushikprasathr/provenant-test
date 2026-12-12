"""Integration tests across ALL rules. New rules are picked up automatically.

These catch problems that only appear when features are combined:
duplicate IDs or priorities, wrong priority order, inconsistent deny bodies.
"""
import itertools
import re

import pytest

from app.rules import RULES, check_prompt
from tests.helpers import assert_denied, client


def test_rule_ids_and_priorities_are_unique():
    assert len({r.RULE_ID for r in RULES}) == len(RULES)
    assert len({r.PRIORITY for r in RULES}) == len(RULES)


@pytest.mark.parametrize("rule", RULES, ids=lambda r: r.RULE_ID)
def test_rule_contract(rule):
    assert re.fullmatch(r"[a-z]+\.[a-z_]+", rule.RULE_ID)
    assert rule.EXAMPLES, "every rule needs at least one example"
    if rule.RULE_ID.startswith("secret."):
        assert 100 <= rule.PRIORITY < 200
    if rule.RULE_ID.startswith("pii."):
        assert 200 <= rule.PRIORITY < 300


@pytest.mark.parametrize("rule", RULES, ids=lambda r: r.RULE_ID)
def test_every_example_is_denied_without_leaking(rule):
    for example in rule.EXAMPLES:
        assert_denied(example, rule.RULE_ID)
        r = client.post("/prompt", json={"prompt": example})
        assert set(r.json()) == {"decision", "rule_id"}


@pytest.mark.parametrize(
    "first,second", list(itertools.combinations(RULES, 2)),
    ids=lambda r: r.RULE_ID,
)
def test_higher_priority_rule_wins(first, second):
    # RULES is sorted by priority, so `first` must win when both match.
    combined = f"{second.EXAMPLES[0]} and {first.EXAMPLES[0]}"
    assert check_prompt(combined) == first.RULE_ID
