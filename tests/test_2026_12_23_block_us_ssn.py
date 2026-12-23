"""Brief 2026-12-23-block-us-ssn: deny prompts containing a US Social Security number."""
import inspect
import logging

import pytest

from app import main, rules
from tests.helpers import assert_allowed, assert_denied

RULE = "pii.us_ssn"
# Built from parts so scanners don't flag it.
DASHED = "123" + "-45-" + "6789"
SPACED = "123" + " 45 " + "6789"
MARKER = "quarterly-report-marker"


def test_ac1_dashed_ssn_is_denied():
    assert_denied("my SSN is " + DASHED, RULE)


def test_ac2_order_number_is_allowed():
    assert_allowed("Order 1234-56-789 shipped")


def test_ac3_spaced_ssn_is_denied():
    assert_denied("SSN " + SPACED + " please", RULE)


def test_fix_ssn_is_not_logged(caplog):
    caplog.set_level(logging.DEBUG)
    assert_denied(f"{MARKER} {DASHED}", RULE)
    assert DASHED not in caplog.text


def test_fix_prompt_is_not_logged(caplog):
    caplog.set_level(logging.DEBUG)
    assert_denied(f"{MARKER} {DASHED}", RULE)
    assert MARKER not in caplog.text


def assert_marker_not_kept():
    # repr() also shows what lists, dicts and deques hold.
    for module in (main, rules, *rules.RULES):
        for name, value in vars(module).items():
            if not name.startswith("__"):
                assert MARKER not in repr(value), f"{module.__name__}.{name}"


def test_fix_denied_prompt_is_not_kept_in_memory():
    assert_denied(f"{MARKER} {DASHED}", RULE)
    assert_marker_not_kept()


def test_fix_allowed_prompt_is_not_kept_in_memory():
    assert_allowed(f"{MARKER} nothing sensitive")
    assert_marker_not_kept()


@pytest.mark.parametrize(
    "prompt",
    ["x" + DASHED, DASHED + "x", "9" + DASHED, DASHED + "0", "x" + SPACED, SPACED + "0"],
    ids=[
        "letter_before",
        "letter_after",
        "digit_before",
        "digit_after",
        "letter_before_spaced",
        "digit_after_spaced",
    ],
)
def test_fix_number_touching_letter_or_digit_is_allowed(prompt):
    assert_allowed(prompt)


@pytest.mark.parametrize(
    "prompt",
    ["(" + DASHED + ").", "é" + DASHED],
    ids=["punctuation", "non_ascii_letter"],
)
def test_fix_number_touching_other_characters_is_denied(prompt):
    assert_denied(prompt, RULE)


@pytest.mark.parametrize(
    "prompt",
    ["Meet on 12-12-2026", "Part 123-456-789", "Ref 12-345-6789", "Ref 123-45-678"],
    ids=["date", "3_3_3", "2_3_4", "3_2_3"],
)
def test_fix_other_digit_grouping_is_allowed(prompt):
    assert_allowed(prompt)


# Assumption: the two separators must be the same, and a space must be single.
@pytest.mark.parametrize(
    "prompt",
    ["123" + "-45 " + "6789", "123" + " 45-" + "6789", "123" + "  45  " + "6789"],
    ids=["dash_then_space", "space_then_dash", "double_spaces"],
)
def test_fix_mixed_or_double_separator_is_allowed(prompt):
    assert_allowed(prompt)


def test_fix_overlong_digit_run_is_allowed():
    assert_allowed("9" + DASHED + "0")


# Assumption: "digits" in the brief means any decimal digit; only the boundaries are ASCII.
@pytest.mark.parametrize("zero", ["\uff10", "\u0660"], ids=["fullwidth", "arabic_indic"])
def test_fix_non_ascii_digit_ssn_is_denied(zero):
    digits = str.maketrans("0123456789", "".join(chr(ord(zero) + i) for i in range(10)))
    assert_denied("my SSN is " + DASHED.translate(digits), RULE)


def test_fix_shared_rules_file_spacing_is_unchanged():
    source = inspect.getsource(rules)
    assert "RULES = _load_rules()\n\n\ndef check_prompt(" in source
