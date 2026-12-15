"""Tests for scripts/check_briefs.py (the brief format check run in CI)."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("check_briefs", ROOT / "scripts" / "check_briefs.py")
cb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cb)

GOOD = """---
id: 2026-12-16-block-card
title: Block card numbers
version: 1
status: ready
author: kaushikprasathr
builds_on: [none]
modules: [policy]
---

# Block card numbers

## Product intent
Stop card numbers reaching the provider.

## Users & roles
API callers; no role change.

## Modules
policy: one new rule.

## Requirements
Deny 16-digit card numbers with rule `pii.card_number`, priority 220.

## Tenancy & data
No change: nothing new stored.

## Security
Never return or log the number.

## Non-functional requirements
No change.

## Stack
No change: see docs/knowledge/architecture.md.

## Acceptance criteria
- **AC-1**: `4111 1111 1111 1111` is denied with `pii.card_number`.
- **AC-2**: a 10-digit order number is allowed.

## Out of scope
Luhn validation.

## Assumptions
None.

## Open questions
None.
"""


def write(tmp_path, text=GOOD, name="2026-12-16-block-card.md"):
    p = tmp_path / name
    p.write_text(text)
    return p


def test_good_brief_passes(tmp_path):
    assert cb.check(write(tmp_path)) == []


def test_template_fails_until_filled():
    assert cb.check(ROOT / "briefs" / "TEMPLATE.md")  # not a dated name, so rejected


@pytest.mark.parametrize("change, expected", [
    (lambda t: t.replace("## Security\nNever return or log the number.\n\n", ""), "missing section '## Security'"),
    (lambda t: t.replace("Luhn validation.", ""), "section '## Out of scope' is empty"),
    (lambda t: t.replace("status: ready", "status: draft"), "only 'ready' briefs may merge"),
    (lambda t: t.replace("## Open questions\nNone.", "## Open questions\n- Which card brands?"), "open questions must be resolved"),
    (lambda t: t.replace("id: 2026-12-16-block-card", "id: something-else"), "must equal the file name"),
    (lambda t: t.replace("- **AC-1**", "- AC one").replace("- **AC-2**", "- AC two"), "no acceptance criteria"),
    (lambda t: t.replace("**AC-2**", "**AC-1**"), "IDs must be unique"),
    (lambda t: t.replace("Luhn validation.", "{{non-goals}}"), "placeholder"),
    (lambda t: t.replace("author: kaushikprasathr", "author:"), "'author' is missing"),
    (lambda t: t.replace("version: 1", "version: v1"), "version must be a whole number"),
])
def test_bad_brief_is_rejected(tmp_path, change, expected):
    problems = cb.check(write(tmp_path, change(GOOD)))
    assert any(expected in p for p in problems), problems


def test_bad_file_name_is_rejected(tmp_path):
    assert "file name" in cb.check(write(tmp_path, name="Block_Card.md"))[0]


def test_legacy_briefs_are_skipped(tmp_path, capsys):
    assert cb.main([str(ROOT / "briefs" / "003-block-email.md")]) == 0
    assert "no structured briefs" in capsys.readouterr().out
