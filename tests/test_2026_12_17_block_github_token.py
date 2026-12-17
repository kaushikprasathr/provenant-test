import logging
import string
import time

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app.rules import github_token
from tests.helpers import SECRET, assert_allowed, assert_denied, client

RULE = "secret.github_token"
STD_PREFIXES = ("ghp_", "gho_", "ghu_", "ghs_", "ghr_")
ALNUM = string.ascii_letters + string.digits
TAIL = ALNUM + "-_"

# All fixtures are fake and built from parts so scanners don't flag the source.
STD = {p: p + "A" * 36 for p in STD_PREFIXES}
TOKEN = STD["ghp_"]
LONG = "ghp_" + "A" * 60
FINE_MIN = "github_pat_" + "A" * 20
FINE_FULL = "github_pat_" + "A" * 22 + "_" + "A" * 59
NEW_MIN = "ghs_" + "12345" + "_eyJ" + "A" * 20
NEW_FULL = "ghs_" + "12345" + "_eyJ" + "A" * 33 + ".eyJ" + "A" * 40 + "." + "A" * 40

# Varied characters so that partial leaks (prefix + start, tail) are detectable.
MIXED = (ALNUM * 2)[:40]
VARIED = {
    "std": "ghp_" + MIXED[:36],
    "fine": "github_pat_" + MIXED[:22] + "_" + MIXED[:40],
    "new": "ghs_" + "98765" + "_eyJ" + MIXED[:30] + ".eyJ" + MIXED[:20],
}

PHONE = "555-123-4567"
EMAIL = "jane.doe@example.com"
CARD = "4111" + "1111" * 3
IBAN = "DE89" + "3704" + "0044" + "0532" + "0130" + "00"


# ---------------------------------------------------------------- AC-1

@pytest.mark.parametrize("prefix", STD_PREFIXES)
def test_ac1_standard_prefixes_denied(prefix):
    assert_denied(STD[prefix], RULE)


@pytest.mark.parametrize("prefix", STD_PREFIXES)
def test_ac1_long_token_denied(prefix):
    assert_denied(prefix + "A" * 60, RULE)


def test_ac1_longer_run_inside_sentence_denied():
    assert_denied("here: " + LONG + " thanks", RULE)


def test_ac1_digits_and_mixed_case_body_denied():
    assert_denied("ghp_" + "0123456789" * 3 + "abcdef", RULE)
    assert_denied("gho_" + "aZ" * 18, RULE)


@given(
    prefix=st.sampled_from(STD_PREFIXES),
    body=st.text(alphabet=ALNUM, min_size=36, max_size=120),
    before=st.text(max_size=20),
    after=st.text(max_size=20),
)
@settings(max_examples=300, deadline=None)
def test_ac1_property_standard_token_always_matches(prefix, body, before, after):
    assert github_token.matches(prefix + body) is True
    assert github_token.matches(before + prefix + body + after) is True


# ---------------------------------------------------------------- AC-2

def test_ac2_fine_grained_minimum_denied():
    assert_denied(FINE_MIN, RULE)


def test_ac2_fine_grained_full_shape_denied():
    assert_denied(FINE_FULL, RULE)


def test_ac2_fine_grained_longer_runs_denied():
    assert_denied("github_pat_" + "A" * 80, RULE)
    assert_denied("github_pat_" + "0123456789abcdefghij", RULE)


@given(
    body=st.text(alphabet=ALNUM, min_size=20, max_size=120),
    before=st.text(max_size=20),
    after=st.text(max_size=20),
)
@settings(max_examples=300, deadline=None)
def test_ac2_property_fine_grained_token_always_matches(body, before, after):
    assert github_token.matches("github_pat_" + body) is True
    assert github_token.matches(before + "github_pat_" + body + after) is True


# ---------------------------------------------------------------- AC-3

def test_ac3_new_installation_minimum_denied():
    assert_denied(NEW_MIN, RULE)


def test_ac3_new_installation_three_jwt_parts_denied():
    assert_denied(NEW_FULL, RULE)


def test_ac3_new_installation_tail_with_dash_and_underscore_denied():
    assert_denied("ghs_12345_eyJ" + "-_" * 10, RULE)
    assert_denied("ghs_12345_eyJ" + "a-b_c" * 4, RULE)


def test_ac3_new_installation_letter_app_id_and_long_app_id_denied():
    assert_denied("ghs_" + "Iv1abc" + "_eyJ" + "A" * 20, RULE)
    assert_denied("ghs_" + "7" + "_eyJ" + "A" * 20, RULE)
    assert_denied("ghs_" + "9" * 50 + "_eyJ" + "A" * 20, RULE)


@given(
    app_id=st.text(alphabet=ALNUM, min_size=1, max_size=30),
    tail=st.text(alphabet=TAIL, min_size=20, max_size=100),
    before=st.text(max_size=20),
    after=st.text(max_size=20),
)
@settings(max_examples=300, deadline=None)
def test_ac3_property_new_installation_token_always_matches(app_id, tail, before, after):
    token = "ghs_" + app_id + "_eyJ" + tail
    assert github_token.matches(token) is True
    assert github_token.matches(before + token + after) is True


# ---------------------------------------------------------------- AC-4

@pytest.mark.parametrize("kind", sorted(VARIED))
def test_ac4_denial_no_provider_call_and_no_token_data(kind, caplog):
    token = VARIED[kind]
    prompt = f"please use {token} now"
    assert_denied(prompt, RULE)
    with caplog.at_level(logging.DEBUG):
        r = client.post("/prompt", json={"prompt": prompt})
    assert r.status_code == 403
    assert set(r.json()) == {"decision", "rule_id"}
    parts = (token, token[:10], token[-10:], token[:20], MIXED[:20], MIXED[10:30])
    for part in parts:
        assert part not in r.text
        assert part not in caplog.text


def test_ac4_rule_keeps_no_state():
    before = {k: repr(v) for k, v in vars(github_token).items()}
    assert github_token.matches(f"x {VARIED['std']} y") is True
    assert github_token.matches(f"x {VARIED['new']} y") is True
    assert github_token.matches("nothing here") is False
    after = {k: repr(v) for k, v in vars(github_token).items()}
    assert before == after
    assert not any(MIXED[:20] in v for v in after.values())


def test_ac4_rule_metadata():
    assert github_token.RULE_ID == RULE
    assert github_token.PRIORITY == 110


# ---------------------------------------------------------------- AC-5

@pytest.mark.parametrize(
    "template",
    [
        "TOKEN={t}",
        "https://{t}@github.com/org/repo",
        "x{t}",
        "{t}x",
        "export GITHUB_TOKEN={t}\n",
        "\n{t}\n",
        "7{t}7",
        "_{t}_",
        '"{t}"',
        "é{t}é",
        "{t}{t}",
    ],
)
@pytest.mark.parametrize("token", [TOKEN, FINE_MIN, NEW_MIN], ids=["std", "fine", "new"])
def test_ac5_touching_text_denied(template, token):
    assert_denied(template.format(t=token), RULE)


def test_ac5_url_form_exact_brief_example_denied():
    assert_denied("https://" + "ghp_" + "A" * 36 + "@github.com/org/repo", RULE)


def test_ac5_directly_after_letter_denied():
    assert_denied("x" + "ghp_" + "A" * 36, RULE)


def test_ac5_token_directly_after_other_prefix_text_denied():
    assert_denied("ghp_" + "A" * 10 + TOKEN, RULE)
    assert_denied("github_pat_" + TOKEN, RULE)
    assert_denied("ghs_" + NEW_MIN, RULE)


# ---------------------------------------------------------------- AC-6

@pytest.mark.parametrize(
    "prompt",
    [
        "what does ghp_ mean?",
        "what is github_pat_ for?",
        "ghp_abc123",
        "ghp_" + "*" * 36,
        "gho_" + "*" * 36,
        "github_pat_" + "*" * 20,
        "ghs_12345_eyJ" + "*" * 20,
        "ghp_" + "*" * 10 + "A" * 26,
        "ghp_" + "x" * 3 + "..." + "x" * 3,
        "gho_ ghu_ ghs_ ghr_ ghp_ github_pat_",
    ],
)
def test_ac6_prefix_short_masked_allowed(prompt):
    assert_allowed(prompt)


# ---------------------------------------------------------------- AC-7

@pytest.mark.parametrize("prefix", STD_PREFIXES)
def test_ac7_standard_35_allowed(prefix):
    assert_allowed(prefix + "A" * 35)


def test_ac7_fine_grained_19_allowed():
    assert_allowed("github_pat_" + "A" * 19)


def test_ac7_new_installation_tail_19_allowed():
    assert_allowed("ghs_" + "12345" + "_eyJ" + "A" * 19)


def test_ac7_near_misses_with_separators_allowed():
    assert_allowed("ghp_" + "A" * 35 + "-" + "A" * 36)
    assert_allowed("ghp_" + "A" * 18 + "_" + "A" * 18)
    assert_allowed("ghp_" + "A" * 35 + " " + "A" * 5)
    assert_allowed("github_pat_" + "A" * 19 + "_" + "A" * 59)
    assert_allowed("github_pat_" + "A" * 19 + "." + "A" * 59)
    assert_allowed("ghs_12345_eyJ" + "A" * 19 + "." + "A" * 40)
    assert_allowed("ghs_12345_eyJ" + "A" * 19 + " " + "A" * 40)


def test_ac7_tail_nineteen_plus_allowed_char_is_twenty_denied():
    assert_denied("ghs_12345_eyJ" + "A" * 19 + "_", RULE)
    assert_denied("ghs_12345_eyJ" + "A" * 19 + "-", RULE)
    assert_denied("ghs_12345_eyJ" + "A" * 19 + "9", RULE)


def test_ac7_non_ascii_characters_do_not_count():
    assert_allowed("ghp_" + "\u0663" * 36)  # Arabic-Indic digits
    assert_allowed("ghp_" + "\u00e9" * 36)
    assert_allowed("ghp_" + "A" * 35 + "\u00e9")
    assert_allowed("ghp_" + "\uff21" * 36)  # fullwidth A
    assert_allowed("github_pat_" + "A" * 19 + "\u00e9")
    assert_allowed("ghs_12345_eyJ" + "A" * 19 + "\u00e9")
    assert_allowed("ghs_\u0663\u0663_eyJ" + "A" * 20)


def test_ac7_new_installation_malformed_app_id_allowed():
    assert_allowed("ghs__eyJ" + "A" * 20)
    assert_allowed("ghs_12_345_eyJ" + "A" * 20)
    assert_allowed("ghs_12345_eyJ")
    assert_allowed("ghs_12345eyJ" + "A" * 20)
    assert_allowed("ghp_12345_eyJ" + "A" * 20)


@given(
    prefix=st.sampled_from(STD_PREFIXES),
    body=st.text(alphabet=ALNUM, max_size=35),
)
@settings(max_examples=300, deadline=None)
def test_ac7_property_short_standard_never_matches(prefix, body):
    assert github_token.matches(prefix + body) is False


@given(body=st.text(alphabet=ALNUM, max_size=19))
@settings(max_examples=200, deadline=None)
def test_ac7_property_short_fine_grained_never_matches(body):
    assert github_token.matches("github_pat_" + body) is False


@given(
    app_id=st.text(alphabet=ALNUM, min_size=1, max_size=20),
    tail=st.text(alphabet=TAIL, max_size=19),
)
@settings(max_examples=300, deadline=None)
def test_ac7_property_short_new_installation_never_matches(app_id, tail):
    assert github_token.matches("ghs_" + app_id + "_eyJ" + tail) is False


# ---------------------------------------------------------------- AC-8

def test_ac8_ordinary_name_allowed():
    assert_allowed("github_pat_rotation_policy")


def test_ac8_uppercase_prefix_allowed():
    assert_allowed("GHP_" + "A" * 36)


@pytest.mark.parametrize(
    "prompt",
    [
        "Ghp_" + "A" * 36,
        "gHp_" + "A" * 36,
        "GHO_" + "A" * 36,
        "GHS_" + "A" * 36,
        "GITHUB_PAT_" + "A" * 20,
        "Github_pat_" + "A" * 20,
        "github_PAT_" + "A" * 20,
        "ghs_12345_EYJ" + "A" * 20,
        "ghs_12345_eyj" + "A" * 20,
        "ghs_12345_Eyj" + "A" * 20,
        "GHS_12345_eyJ" + "A" * 20,
    ],
)
def test_ac8_case_variants_allowed(prompt):
    assert_allowed(prompt)


@pytest.mark.parametrize("prompt", ["ghx_" + "A" * 36, "ghq_" + "A" * 36, "ghp" + "A" * 36, "ghp-" + "A" * 36, "gh_" + "A" * 36, "githubpat_" + "A" * 20, "github-pat_" + "A" * 20])
def test_ac8_other_prefixes_allowed(prompt):
    assert_allowed(prompt)


@given(letter=st.sampled_from([c for c in string.ascii_lowercase if c not in "pousr"]))
@settings(max_examples=50, deadline=None)
def test_ac8_property_other_gh_prefix_letters_never_match(letter):
    assert github_token.matches("gh" + letter + "_" + "A" * 60) is False


# ---------------------------------------------------------------- AC-9

def test_ac9_invalid_candidate_does_not_hide_valid_one():
    assert_denied("ghp_abc123 then " + "ghp_" + "A" * 36, RULE)


def test_ac9_other_short_candidates_before_valid_token():
    assert_denied("ghs_12345_eyJ" + "A" * 19 + " " + TOKEN, RULE)
    assert_denied("github_pat_" + "A" * 19 + " " + TOKEN, RULE)
    assert_denied("ghp_" + "A" * 35 + " " + FINE_MIN, RULE)
    assert_denied("ghp_" + "A" * 35 + " " + NEW_MIN, RULE)
    assert_denied("ghp_ " + "github_pat_ " + NEW_MIN, RULE)


def test_ac9_many_short_candidates_then_one_valid_token():
    junk = "ghp_abc123 github_pat_x ghs_1_eyJabc gho_" + "A" * 35 + " "
    assert_denied(junk * 200 + FINE_MIN, RULE)
    assert_denied(junk * 200 + TOKEN + " " + junk, RULE)


def test_ac9_valid_token_nested_in_invalid_candidate_denied():
    assert_denied("ghp_" + "A" * 10 + TOKEN, RULE)
    assert_denied("ghs_" + "ghs_" + "12345" + "_eyJ" + "A" * 20, RULE)


# ---------------------------------------------------------------- AC-10

@pytest.mark.parametrize("token", [TOKEN, FINE_MIN, NEW_MIN], ids=["std", "fine", "new"])
def test_ac10_aws_key_wins(token):
    assert_denied(f"{token} {SECRET}", "secret.aws_access_key")
    assert_denied(f"{SECRET} {token}", "secret.aws_access_key")


@pytest.mark.parametrize("pii", [PHONE, EMAIL, CARD, IBAN], ids=["phone", "email", "card", "iban"])
@pytest.mark.parametrize("token", [TOKEN, FINE_MIN, NEW_MIN], ids=["std", "fine", "new"])
def test_ac10_github_beats_pii(token, pii):
    assert_denied(f"{token} {pii}", RULE)
    assert_denied(f"{pii} {token}", RULE)


def test_ac10_pii_fixtures_are_denied_on_their_own():
    assert_denied(PHONE, "pii.phone_number")
    assert_denied(EMAIL, "pii.email_address")
    assert_denied(CARD, "pii.credit_card")
    assert_denied(IBAN, "pii.iban")


def test_ac10_token_in_url_looks_like_email_but_github_wins():
    assert_denied("https://" + TOKEN + "@github.com/org/repo", RULE)


def test_ac10_all_together_aws_wins():
    assert_denied(f"{PHONE} {EMAIL} {CARD} {IBAN} {TOKEN} {SECRET}", "secret.aws_access_key")
    assert_denied(f"{PHONE} {EMAIL} {CARD} {IBAN} {TOKEN}", RULE)


# ---------------------------------------------------------------- AC-11

N = 1_000_000
TOKEN_AT_END = "ghp_" + "A" * 36
BIG = [
    ("ghs_" + "A" * N, True),
    ("ghs_" * 250_000, False),
    ("ghp_" * 250_000, False),
    ("gho_" * 250_000, False),
    ("github_pat_" * 90_910, False),
    ("gh" * 500_000, False),
    (("ghs_" + "A" * 35 + " ") * (N // 40 + 1), False),
    (("ghp_" + "A" * 35 + " ") * (N // 40 + 1), False),
    (("github_pat_" + "A" * 19 + " ") * (N // 31 + 1), False),
    (("ghs_12345_eyJ" + "A" * 19 + " ") * (N // 33 + 1), False),
    (("ghs_" + "A" * 30 + "_") * (N // 35 + 1), False),
    (("ghs_" + "A" * 30) * (N // 34 + 1), False),
    (("ghs_" + "1" * 30 + "_ey") * (N // 37 + 1), False),
    ("ghs_" + "1" * N + "_eyJ" + "A" * 19, True),
    ("ghs_" + "1_" * 500_000, False),
    ("ghs_1_eyJ" * 111_112, True),
    ("ghs_" * 250_000 + TOKEN_AT_END, True),
    ("ghs_1_" * 170_000 + NEW_MIN, True),
    ("github_pat_" * 90_910 + FINE_MIN, True),
    ("A" * N, False),
]


@pytest.mark.parametrize("prompt,expected", BIG, ids=[f"big-{i}" for i in range(len(BIG))])
def test_ac11_large_prompt_is_fast(prompt, expected):
    assert len(prompt) >= 1_000_000
    start = time.perf_counter()
    result = github_token.matches(prompt)
    elapsed = time.perf_counter() - start
    assert result is expected
    assert elapsed < 2.0
