import logging
import re
import string
import time

import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

from app.rules import iban
from tests.helpers import SECRET, assert_allowed, assert_denied, client

RULE = "pii.iban"


# Reference implementation of ISO 13616 used only to build and sanity-check fixtures.
def _digits(s: str) -> str:
    return "".join(str(int(c, 36)) for c in s)


def ref_checksum_ok(compact: str) -> bool:
    return int(_digits(compact[4:] + compact[:4])) % 97 == 1


def make_iban(cc: str, bban: str) -> str:
    check = 98 - int(_digits(bban + cc + "00")) % 97
    return f"{cc}{check:02d}{bban}"


def grouped(s: str) -> str:
    return " ".join(s[i : i + 4] for i in range(0, len(s), 4))


def chain_has_valid_prefix(text: str) -> bool:
    """True if the leading chain of single-space groups has a valid 15-34 char prefix."""
    chain = []
    for token in text.split(" "):
        if not re.fullmatch(r"[A-Z0-9]{1,4}", token):
            break
        chain.append(token)
    return any(
        15 <= len("".join(chain[:k])) <= 34 and ref_checksum_ok("".join(chain[:k]))
        for k in range(1, len(chain) + 1)
    )


def clean_iban(cc: str, length: int) -> str:
    """A checksum-valid IBAN of the given length with no valid shorter group prefix."""
    for n in range(10_000):
        bban = str(n).zfill(length - 4)[-(length - 4) :]
        candidate = make_iban(cc, bban)
        prefixes_ok = not any(
            ref_checksum_ok(candidate[:k]) for k in range(16, min(length, 34) + 1, 4) if k < length
        )
        if prefixes_ok:
            return candidate
    raise AssertionError("no fixture found")


DE = "DE89" + "3704" + "0044" + "0532" + "0130" + "00"
GB = "GB82" + "WEST" + "1234" + "5698" + "7654" + "32"
FR = "FR14" + "2004" + "1010" + "0505" + "0001" + "3M02" + "606"
NL = "NL91" + "ABNA" + "0417" + "1643" + "00"
BE = "BE68" + "5390" + "0754" + "7034"
NO = "NO93" + "8601" + "1117" + "947"
DE_BAD = DE[:-1] + "1"

assert all(ref_checksum_ok(x) for x in (DE, GB, FR, NL, BE, NO))
assert not ref_checksum_ok(DE_BAD)
assert (len(DE), len(GB), len(FR), len(NL), len(BE), len(NO)) == (22, 22, 27, 18, 16, 15)
assert make_iban("DE", DE[4:]) == DE
assert not any(chain_has_valid_prefix(grouped(x)) for x in (DE_BAD,))

CODE_ORDER = "AB" + "12"
CODE_DE = "DE" + "89"
CODE_GB = "GB" + "82"

LEN14 = clean_iban("DE", 14)
LEN35 = clean_iban("DE", 35)
LEN34 = clean_iban("DE", 34)
LEN15 = clean_iban("DE", 15)
assert ref_checksum_ok(LEN14) and ref_checksum_ok(LEN35)


# ---------------------------------------------------------------- AC-1

def test_ac1_unspaced_valid_ibans_denied():
    for value in (DE, GB, FR, NL):
        assert_denied(value, RULE)


def test_ac1_iban_inside_sentence_denied():
    assert_denied(f"please send money to {GB} before friday", RULE)


@pytest.mark.parametrize("length", range(15, 35))
def test_ac1_every_length_from_15_to_34_denied(length):
    value = make_iban("DE", "7" * (length - 4))
    assert len(value) == length and ref_checksum_ok(value)
    assert iban.matches(value) is True
    assert iban.matches(f"x {value} y") is True


@pytest.mark.parametrize("value", [NO, LEN34, LEN15])
def test_ac1_boundary_lengths_denied(value):
    assert iban.matches(value) is True


@given(
    cc=st.text(alphabet=string.ascii_uppercase, min_size=2, max_size=2),
    bban=st.text(alphabet=string.ascii_uppercase + string.digits, min_size=11, max_size=30),
)
@settings(max_examples=300, deadline=None)
def test_ac1_property_any_valid_unspaced_iban_matches(cc, bban):
    value = make_iban(cc, bban)
    assert iban.matches(value) is True
    assert iban.matches(f"pay {value}, thanks") is True
    assert iban.matches(value.lower()) is False


# ---------------------------------------------------------------- AC-2

def test_ac2_short_lookalike_codes_allowed():
    assert_allowed(f"Order {CODE_ORDER} shipped")
    assert_allowed(f"Ref {CODE_DE} confirmed")
    assert_allowed(f"Gate {CODE_GB} is open")


def test_ac2_short_grouped_prefixes_allowed():
    assert_allowed(f"Ref {CODE_DE} 3704 0044")
    assert_allowed(f"Ref {CODE_DE} 3704")


def test_ac2_valid_checksum_but_too_short_or_too_long_allowed():
    assert len(LEN14) == 14 and len(LEN35) == 35
    assert iban.matches(LEN14) is False
    assert iban.matches(grouped(LEN14)) is False
    assert iban.matches(LEN35) is False
    assert iban.matches(grouped(LEN35)) is False
    assert not chain_has_valid_prefix(grouped(LEN35))
    assert_allowed(f"ref {LEN14} ok")


def test_ac3_grouped_15_and_34_chars_denied():
    assert iban.matches(grouped(LEN34)) is True
    assert iban.matches(grouped(LEN15)) is True


# ---------------------------------------------------------------- AC-3

def test_ac3_grouped_ibans_denied():
    assert_denied(f"pay to {grouped(DE)} today", RULE)
    assert_denied(grouped(GB), RULE)
    assert_denied(f"{grouped(BE)} 2026 rent", RULE)


def test_ac3_grouped_with_short_last_group_of_each_size():
    for length in (15, 16, 17, 18):
        value = make_iban("DE", "7" * (length - 4))
        assert (length % 4 or 4) == len(grouped(value).split(" ")[-1])
        assert iban.matches(grouped(value)) is True


def test_ac3_following_groups_do_not_hide_iban():
    assert_denied(f"{grouped(BE)} rent", RULE)
    assert_denied(f"{grouped(BE)} 2026", RULE)
    assert_denied(f"{grouped(BE)} 2026 2027 2028 2029 2030 2031", RULE)
    assert_denied(f"{grouped(DE)} 2026", RULE)
    assert_denied(f"{grouped(DE)} 12", RULE)


def test_ac3_unspaced_iban_followed_by_group_denied():
    assert_denied(f"{DE} 2026", RULE)


def test_ac3_chain_may_start_after_other_groups():
    assert not chain_has_valid_prefix(f"{CODE_ORDER} {grouped(DE)}")
    assert_denied(f"{CODE_ORDER} {grouped(DE)}", RULE)
    assert_denied(f"1234 5678 {grouped(GB)}", RULE)


@given(
    cc=st.text(alphabet=string.ascii_uppercase, min_size=2, max_size=2),
    bban=st.text(alphabet=string.ascii_uppercase + string.digits, min_size=11, max_size=30),
)
@settings(max_examples=300, deadline=None)
def test_ac3_property_any_valid_grouped_iban_matches(cc, bban):
    value = make_iban(cc, bban)
    assert iban.matches(grouped(value)) is True
    assert iban.matches(f"({grouped(value)}).") is True
    assert iban.matches(grouped(value).lower()) is False


# ---------------------------------------------------------------- AC-4

def test_ac4_checksum_failure_allowed():
    assert_allowed(DE_BAD)
    assert_allowed(grouped(DE_BAD))
    assert_allowed(f"pay to {grouped(DE_BAD)} today")


def test_ac4_changed_check_digits_allowed():
    for check in ("00", "01", "88", "90", "99"):
        value = DE[:2] + check + DE[4:]
        assert not ref_checksum_ok(value)
        assert iban.matches(value) is False
        assert iban.matches(grouped(value)) is False


def test_ac4_every_single_digit_change_fails():
    for i in range(2, len(DE)):
        for ch in "0123456789":
            if ch == DE[i]:
                continue
            value = DE[:i] + ch + DE[i + 1 :]
            assert not ref_checksum_ok(value)
            assert iban.matches(value) is False


# ---------------------------------------------------------------- AC-5

def test_ac5_denial_has_no_provider_call_and_no_iban_data(caplog):
    prompt = f"iban {NL} thanks"
    assert_denied(prompt, RULE)
    with caplog.at_level(logging.DEBUG):
        r = client.post("/prompt", json={"prompt": prompt})
    assert r.status_code == 403
    assert set(r.json()) == {"decision", "rule_id"}
    for part in (NL, NL[:4], NL[-4:], grouped(NL)):
        assert part not in r.text
        assert part not in caplog.text
    assert not any(c.isdigit() for c in r.text)


def test_ac5_grouped_denial_has_no_iban_data(caplog):
    prompt = f"iban {grouped(GB)} thanks"
    assert_denied(prompt, RULE)
    with caplog.at_level(logging.DEBUG):
        r = client.post("/prompt", json={"prompt": prompt})
    assert set(r.json()) == {"decision", "rule_id"}
    for part in (GB, grouped(GB), "WEST", "1234", "5698"):
        assert part not in r.text
        assert part not in caplog.text


def test_ac5_rule_keeps_no_match_in_module_state():
    prompt = f"iban {NL} thanks"
    before = {k: repr(v) for k, v in vars(iban).items()}
    assert iban.matches(prompt) is True
    assert iban.matches(f"iban {grouped(NL)} thanks") is True
    after = {k: repr(v) for k, v in vars(iban).items()}
    assert before == after
    assert not any(NL in v for v in after.values())


def test_ac5_rule_metadata():
    assert iban.RULE_ID == "pii.iban"
    assert iban.PRIORITY == 230


# ---------------------------------------------------------------- AC-6

def test_ac6_punctuation_denied_adjacent_alnum_allowed():
    assert_denied(f"iban:{DE}.", RULE)
    assert_denied(f"({grouped(GB)})", RULE)
    assert_allowed("X" + DE)
    assert_allowed("1" + DE)
    assert_allowed(DE + "x")


@pytest.mark.parametrize("ch", list(".,;:!?()[]{}<>\"'/\\_#*=&|~^%$`") + ["é", "\n", "\t", "\u00a0", "—"])
def test_ac6_touching_non_alphanumeric_denied(ch):
    assert iban.matches(ch + DE + ch) is True
    assert iban.matches(ch + grouped(GB) + ch) is True
    assert iban.matches(ch + DE) is True
    assert iban.matches(DE + ch) is True


def test_ac6_json_like_and_multiline_denied():
    assert_denied('{"iban":"' + DE + '"}', RULE)
    assert_denied("first line\n" + DE + "\nlast line", RULE)
    assert_denied(f"a {DE} b {GB}", RULE)


@pytest.mark.parametrize("ch", ["X", "a", "z", "Z", "0", "9"])
def test_ac6_preceded_by_ascii_alnum_allowed(ch):
    assert iban.matches(ch + DE) is False
    assert iban.matches(ch + GB) is False
    assert iban.matches(ch + FR) is False
    assert iban.matches(ch + grouped(GB)) is False
    assert iban.matches(f"pay {ch}{DE} now") is False


@pytest.mark.parametrize("ch", ["X", "a", "z", "Z", "0", "9"])
def test_ac6_followed_by_ascii_alnum_allowed(ch):
    for value in (DE, GB, FR, NL):
        extended = value + ch
        assert not (ref_checksum_ok(extended) and len(extended) <= 34)
        assert iban.matches(extended) is False


@pytest.mark.parametrize("value", [DE, GB])
def test_ac6_grouped_followed_by_letter_allowed(value):
    text = grouped(value) + "x"
    assert not chain_has_valid_prefix(text)
    assert iban.matches(text) is False


@given(
    cc=st.text(alphabet=string.ascii_uppercase, min_size=2, max_size=2),
    bban=st.text(alphabet=string.ascii_uppercase + string.digits, min_size=11, max_size=30),
    ch=st.sampled_from(string.ascii_letters + string.digits),
)
@settings(max_examples=300, deadline=None)
def test_ac6_property_alnum_neighbour_blocks_unspaced_iban(cc, bban, ch):
    value = make_iban(cc, bban)
    assert iban.matches(ch + value) is False
    after = value + ch
    assume(not (len(after) <= 34 and ref_checksum_ok(after) and ch in string.ascii_uppercase + string.digits))
    assert iban.matches(after) is False


# ---------------------------------------------------------------- AC-7

def test_ac7_irregular_double_space_lowercase_allowed():
    assert_allowed("DE89 " + "37040044" + " " + "0532013000")
    assert_allowed(grouped(DE).replace(" ", "  ", 1))
    assert_allowed(DE.lower())


def test_ac7_double_space_at_every_position_allowed():
    for value in (DE, GB):
        text = grouped(value)
        positions = [m.start() for m in re.finditer(" ", text)]
        for pos in positions:
            doubled = text[:pos] + "  " + text[pos + 1 :]
            assert not chain_has_valid_prefix(doubled)
            assert iban.matches(doubled) is False


def test_ac7_other_separators_allowed():
    for sep in ("\t", "\n", "-", ".", "_"):
        text = sep.join(DE[i : i + 4] for i in range(0, len(DE), 4))
        assert iban.matches(text) is False


def test_ac7_irregular_group_sizes_allowed():
    for sizes in ((8, 8, 6), (2, 4, 4, 4, 4, 4), (4, 4, 4, 4, 6), (4, 3, 4, 4, 4, 3), (5, 5, 5, 5, 2)):
        parts, pos = [], 0
        for n in sizes:
            parts.append(DE[pos : pos + n])
            pos += n
        assert pos == len(DE)
        text = " ".join(parts)
        assert iban.matches(text) is False, text


def test_ac7_lowercase_forms_allowed():
    assert iban.matches(grouped(DE).lower()) is False
    assert iban.matches(DE[:2].lower() + DE[2:]) is False
    assert iban.matches(GB[:4] + GB[4:8].lower() + GB[8:]) is False
    assert iban.matches(grouped(GB).lower()) is False
    assert_allowed(f"pay to {DE.lower()} today")


def test_ac3_group_followed_by_extra_group_after_one_or_two_spaces():
    assert iban.matches(grouped(DE) + " " + "2026") is True
    assert iban.matches(grouped(DE) + "  2026") is True


# ---------------------------------------------------------------- AC-8

def test_ac8_invalid_candidate_does_not_hide_valid_one():
    assert_denied(f"{DE_BAD} or {DE}", RULE)
    assert_denied(f"{grouped(DE_BAD)} {grouped(DE)}", RULE)


def test_ac8_many_invalid_candidates_then_valid():
    assert_denied(" ".join([DE_BAD] * 50 + [DE]), RULE)
    assert_denied(" ".join([grouped(DE_BAD)] * 20 + [grouped(GB)]), RULE)


def test_ac8_mixed_forms_and_order():
    assert_denied(f"{DE_BAD} then {grouped(GB)}", RULE)
    assert_denied(f"{grouped(DE_BAD)} then {NL}", RULE)
    assert_denied(f"{DE} then {DE_BAD}", RULE)


def test_ac8_invalid_chain_overlapping_valid_chain():
    text = f"{CODE_ORDER} {CODE_DE} 3704 {grouped(GB)}"
    assert iban.matches(text) is True
    text = f"{CODE_ORDER} {grouped(NL)}"
    assert not chain_has_valid_prefix(text)
    assert iban.matches(text) is True


# ---------------------------------------------------------------- AC-9

def test_ac9_lower_priority_number_rule_wins():
    assert_denied(f"pay {DE} key {SECRET}", "secret.aws_access_key")
    assert_denied(f"pay {DE} call 555-123-4567", "pii.phone_number")
    assert_denied(f"pay {DE} mail jane.doe@example.com", "pii.email_address")
    assert_denied(f"pay {DE} card " + "4111" + "1111" * 3, "pii.credit_card")


def test_ac9_order_in_prompt_does_not_matter():
    assert_denied(f"key {SECRET} pay {DE}", "secret.aws_access_key")
    assert_denied(f"call 555-123-4567 pay {DE}", "pii.phone_number")
    assert_denied(f"mail jane.doe@example.com pay {DE}", "pii.email_address")
    assert_denied("card " + "4111" + "1111" * 3 + f" pay {DE}", "pii.credit_card")


def test_ac9_grouped_iban_with_other_rule():
    assert_denied(f"pay {grouped(GB)} key {SECRET}", "secret.aws_access_key")
    assert_denied(f"pay {grouped(GB)} call 555-123-4567", "pii.phone_number")
    assert_denied(f"pay {grouped(GB)} mail jane.doe@example.com", "pii.email_address")
    assert_denied(f"pay {grouped(GB)} card " + "4111" + "1111" * 3, "pii.credit_card")


def test_ac9_iban_alone_still_reports_iban_rule():
    assert_denied(f"pay {GB} thanks", RULE)


# ---------------------------------------------------------------- AC-10

def _no_valid(unit: str, counts) -> bool:
    return not any(ref_checksum_ok(unit * k) for k in counts)


assert _no_valid("AB12", range(4, 9))
assert _no_valid("AB12" + "C" * 14, range(1, 2))
assert _no_valid("DE89", range(4, 9))
assert _no_valid("A1", range(8, 18))

BIG = [
    ("AB12 " * 209716, False),
    (("AB12" + "C" * 14 + " ") * 55554, False),
    ("A1" * 500_000, False),
    ("DE89 " * 209716, False),
    (" " * 1_000_000, False),
    ("A" * 1_000_000, False),
    ("1" * 1_000_000, False),
    ("AB12" + "C" * 1_000_000, False),
    (DE + "0" * 1_000_000, False),
    ("AB12 " * 209716 + DE, True),
    ("AB12 " * 209716 + grouped(GB), True),
    (DE + " " + "AB12 " * 209716, True),
    ("A1 " * 340_000, False),
]


@pytest.mark.parametrize("prompt,expected", BIG, ids=[f"big-{i}" for i in range(len(BIG))])
def test_ac10_large_prompt_is_fast(prompt, expected):
    assert len(prompt) >= 1_000_000
    start = time.perf_counter()
    result = iban.matches(prompt)
    elapsed = time.perf_counter() - start
    assert result is expected
    assert elapsed < 2.0
