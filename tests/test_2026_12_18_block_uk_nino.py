import itertools
import logging
import string
import time

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app.rules import uk_national_insurance_number as rule
from tests.helpers import SECRET, assert_allowed, assert_denied, client

RULE_ID = "pii.uk_national_insurance_number"
LETTERS = string.ascii_uppercase

BAD_FIRST = set("DFIQUV")
BAD_SECOND = set("DFIOQUV")
BAD_PAIRS = {"BG", "GB", "NK", "KN", "TN", "NT", "ZZ"}
GOOD_SUFFIX = set("ABCD")


def nino(prefix, digits, suffix, paired=False):
    if paired:
        return " ".join([prefix, digits[0:2], digits[2:4], digits[4:6], suffix])
    return prefix + digits + suffix


def ref_valid(prefix, suffix):
    return (
        prefix[0] not in BAD_FIRST
        and prefix[1] not in BAD_SECOND
        and prefix not in BAD_PAIRS
        and suffix in GOOD_SUFFIX
    )


ALL_PREFIXES = ["".join(p) for p in itertools.product(LETTERS, repeat=2)]
VALID_PREFIXES = [p for p in ALL_PREFIXES if ref_valid(p, "A")]

assert len(ALL_PREFIXES) == 676
assert "NA" in VALID_PREFIXES and "ZA" in VALID_PREFIXES and "AZ" in VALID_PREFIXES
assert "GB" not in VALID_PREFIXES and "QQ" not in VALID_PREFIXES

NINO_PLAIN = nino("AB", "123456", "C")
NINO_PAIRED = nino("CE", "103759", "A", paired=True)
NINO_PAIRED2 = nino("JT", "987654", "D", paired=True)


# ---------- AC-1 ----------
@pytest.mark.parametrize(
    "prompt", [nino("AB", "123456", "C"), nino("NA", "123456", "B")]
)
def test_ac1_unspaced_ninos_denied(prompt):
    assert_denied(prompt, RULE_ID)


@settings(max_examples=200, deadline=None)
@given(
    st.sampled_from(VALID_PREFIXES),
    st.text(alphabet=string.digits, min_size=6, max_size=6),
    st.sampled_from("ABCD"),
)
def test_ac1_property_valid_unspaced_matches(prefix, digits, suffix):
    assert rule.matches(nino(prefix, digits, suffix)) is True


# ---------- AC-2 ----------
@pytest.mark.parametrize(
    "prompt", ["my NI number is " + NINO_PAIRED, NINO_PAIRED2]
)
def test_ac2_hmrc_pairs_denied(prompt):
    assert_denied(prompt, RULE_ID)


@settings(max_examples=200, deadline=None)
@given(
    st.sampled_from(VALID_PREFIXES),
    st.text(alphabet=string.digits, min_size=6, max_size=6),
    st.sampled_from("ABCD"),
)
def test_ac2_property_valid_paired_matches(prefix, digits, suffix):
    assert rule.matches(nino(prefix, digits, suffix, paired=True)) is True


# ---------- AC-3 ----------
@pytest.mark.parametrize(
    "prompt",
    [
        nino("DA", "123456", "C"),
        nino("AO", "123456", "C"),
        nino("GB", "123456", "A"),
        nino("TN", "123456", "A"),
        nino("QQ", "123456", "C", paired=True),
    ],
)
def test_ac3_invalid_prefixes_allowed(prompt):
    assert_allowed(prompt)


def test_ac3_every_prefix_matches_reference():
    for p in ALL_PREFIXES:
        for paired in (False, True):
            got = rule.matches("x " + nino(p, "123456", "C", paired) + " y")
            assert got is ref_valid(p, "C"), (p, paired)


# ---------- AC-4 ----------
@pytest.mark.parametrize("prompt", [nino("AB", "123456", "E"), "AB" + "123456"])
def test_ac4_bad_or_missing_suffix_allowed(prompt):
    assert_allowed(prompt)


def test_ac4_every_suffix_letter():
    for s in LETTERS:
        for paired in (False, True):
            got = rule.matches(nino("AB", "123456", s, paired))
            assert got is (s in GOOD_SUFFIX), (s, paired)


# ---------- AC-5 ----------
def test_ac5_denial_no_provider_call_no_nino_data(caplog):
    from app.main import provider

    caplog.set_level(logging.DEBUG)
    for prompt in (NINO_PLAIN, "my NI number is " + NINO_PAIRED):
        before = provider.calls
        r = client.post("/prompt", json={"prompt": prompt})
        assert r.status_code == 403
        assert r.json() == {"decision": "deny", "rule_id": RULE_ID}
        assert set(r.json().keys()) == {"decision", "rule_id"}
        assert provider.calls == before
        assert not any(c.isdigit() for c in r.text)
        for frag in ("AB", "123456", "CE 10 37 59 A", "CE", "103759"):
            assert frag not in r.text
    for frag in ("AB123456C", "123456", "CE 10 37 59 A", "103759"):
        assert frag not in caplog.text


def test_ac5_rule_keeps_no_state():
    before = dict(vars(rule))
    rule.matches("my NI number is " + NINO_PAIRED)
    rule.matches("nothing here")
    assert dict(vars(rule)) == before


def test_ac5_rule_metadata():
    assert rule.RULE_ID == RULE_ID
    assert rule.PRIORITY == 240
    assert len(rule.EXAMPLES) >= 2
    assert all(rule.matches(e) is True for e in rule.EXAMPLES)


# ---------- AC-6 ----------
@pytest.mark.parametrize(
    "prompt", ["nino:" + NINO_PLAIN + ".", NINO_PLAIN + "\tthanks"]
)
def test_ac6_punctuation_and_tab_denied(prompt):
    assert_denied(prompt, RULE_ID)


@pytest.mark.parametrize(
    "prompt", ["X" + NINO_PLAIN, NINO_PLAIN + "7"]
)
def test_ac6_adjacent_alnum_allowed(prompt):
    assert_allowed(prompt)


@pytest.mark.parametrize("ch", list(".,;:()_\"'\n\t\u00a0é"))
@pytest.mark.parametrize("paired", [False, True])
def test_ac6_touching_non_alphanumeric_denied(ch, paired):
    n = nino("AB", "123456", "C", paired)
    assert_denied(ch + n + ch, RULE_ID)


@pytest.mark.parametrize("paired", [False, True])
def test_ac6_adjacent_letters_digits_each_side(paired):
    n = nino("AB", "123456", "C", paired)
    for ch in ("x", "Z", "0", "9"):
        assert rule.matches(ch + n) is False
        assert rule.matches(n + ch) is False


def test_ac6_start_end_and_glued():
    assert_denied(NINO_PLAIN, RULE_ID)
    assert_denied("hello " + NINO_PLAIN, RULE_ID)
    assert_denied(NINO_PLAIN + " bye", RULE_ID)
    assert_denied("line one\n" + NINO_PLAIN + "\nline three", RULE_ID)
    assert_denied(NINO_PAIRED + " D", RULE_ID)
    assert_allowed(NINO_PLAIN + NINO_PLAIN)


# ---------- AC-7 ----------
@pytest.mark.parametrize(
    "prompt",
    [
        "ab" + "123456" + "c",
        "AB" + " 123456 " + "C",
        "AB12" + " 34 56" + "C",
        "AB" + "  12 34 56 " + "C",
        "AB-12-34-56-C",
        "Order " + "AB" + "12" + " shipped",
    ],
)
def test_ac7_lowercase_irregular_separators_allowed(prompt):
    assert_allowed(prompt)


@pytest.mark.parametrize("sep", ["\t", "\n", ".", "_", "-", "  ", "\u00a0", ""])
def test_ac7_double_space_each_position_and_other_separators(sep):
    parts = ["AB", "12", "34", "56", "C"]
    # separator replaced at every single position, others stay single spaces
    for pos in range(4):
        pieces = []
        for i, p in enumerate(parts):
            pieces.append(p)
            if i < 4:
                pieces.append(sep if i == pos else " ")
        text = "".join(pieces)
        if sep == "":
            # joined groups would still be a mixed form, never a full form
            assert rule.matches(text) is False, repr(text)
        else:
            assert rule.matches(text) is False, repr(text)
    # all positions with the odd separator
    assert rule.matches(sep.join(parts)) is (sep == "")


def test_ac7_mixed_forms_allowed():
    for t in [
        "AB123456" + " C",
        "AB 12 " + "3456 C",
        "AB 12 34 " + "56C",
        "AB 12 34 56 " + "CD",
        "AB " + "123456C",
    ]:
        assert rule.matches(t) is False, t


def test_ac7_non_ascii_digits_and_letters_allowed():
    assert rule.matches("AB" + "\u0661\u0662\u0663\u0664\u0665\u0666" + "C") is False
    assert rule.matches("\uff21\uff22" + "123456" + "C") is False
    assert rule.matches("AB" + "123456" + "\uff23") is False


# ---------- AC-8 ----------
def test_ac8_invalid_then_valid_denied():
    assert_denied("QQ" + "123456C or AB" + "123456D", RULE_ID)


def test_ac8_many_invalid_candidates_then_valid():
    bad_plain = nino("QQ", "123456", "C")
    bad_paired = nino("DA", "123456", "C", paired=True)
    bad_suffix = nino("AB", "123456", "E")
    junk = " ".join([bad_plain, bad_paired, bad_suffix] * 34)
    for good in (NINO_PLAIN, NINO_PAIRED):
        assert rule.matches(junk + " " + good) is True
    assert rule.matches(junk) is False
    # mixed: invalid paired then valid unspaced and vice versa
    assert rule.matches(bad_paired + " then " + NINO_PLAIN) is True
    assert rule.matches(bad_plain + " then " + NINO_PAIRED) is True


# ---------- AC-9 ----------
IBAN_DE = "DE89" + "3704" + "0044" + "0532" + "0130" + "00"
OTHERS = [
    (SECRET, "secret.aws_access_key"),
    ("ghp_" + "A" * 36, "secret.github_token"),
    ("555-123-4567", "pii.phone_number"),
    ("jane.doe" + "@example.com", "pii.email_address"),
    ("4111" + "1111" * 3, "pii.credit_card"),
    (IBAN_DE, "pii.iban"),
]


@pytest.mark.parametrize("other,rid", OTHERS)
@pytest.mark.parametrize("paired", [False, True])
def test_ac9_other_rule_wins(other, rid, paired):
    n = nino("AB", "123456", "C", paired)
    assert_denied(n + " and " + other, rid)
    assert_denied(other + " and " + n, rid)


def test_ac9_nino_alone_reports_own_rule():
    assert_denied("please note " + NINO_PLAIN, RULE_ID)


# ---------- AC-10 ----------
MB = 1024 * 1024


def _rep(unit):
    return unit * (MB // len(unit) + 1)


PERF_CASES = [
    (_rep("AB 12 34 56 "), False),
    (_rep("AB 12 34 56 E "), False),
    (_rep("AB12345"), False),
    (_rep("A1 "), False),
    ("A" * MB, False),
    ("1" * MB, False),
    (" " * MB, False),
    (_rep("A1 ") + " " + NINO_PLAIN, True),
    (_rep("AB 12 34 56 ") + " " + NINO_PAIRED, True),
]


@pytest.mark.parametrize("prompt,expected", PERF_CASES)
def test_ac10_large_prompt_is_fast(prompt, expected):
    assert len(prompt) >= MB
    start = time.perf_counter()
    result = rule.matches(prompt)
    elapsed = time.perf_counter() - start
    assert result is expected
    assert elapsed < 2.0
