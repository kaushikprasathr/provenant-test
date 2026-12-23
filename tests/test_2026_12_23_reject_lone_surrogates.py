"""Brief 2026-12-23-reject-lone-surrogates: a prompt with a surrogate is rejected."""
import json
import logging
import re
import time

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from app.rules import check_prompt
from tests.helpers import SECRET, assert_allowed, assert_denied, client, provider

FIXED = {"error": "invalid_request"}
PARSE_ERROR = {"detail": "There was an error parsing the body"}
JSON = "application/json"
JSON_CHARSET = "application/json; charset=utf-8"
MARK = "zq" + "marker"  # harmless text that must never come back
SPLIT_KEY = SECRET[:8] + "\ud800" + SECRET[8:]
SURROGATE = re.compile("[\ud800-\udfff]")


def raw(body: bytes, content_type: str = JSON) -> dict:
    """Keyword arguments for a raw POST."""
    return {"content": body, "headers": {"content-type": content_type}}


def as_json(value) -> dict:
    # json.dumps in ASCII mode writes surrogates as \udXXX escapes.
    return raw(json.dumps(value).encode("ascii"))


def prompt_bytes(inside: bytes) -> bytes:
    """A JSON body with these exact bytes inside the prompt string."""
    return b'{"prompt": "hi ' + MARK.encode() + b" " + inside + b' x"}'


def encoded(prompt: str, encoding: str) -> bytes:
    return json.dumps({"prompt": prompt}, ensure_ascii=False).encode(
        encoding, "surrogatepass"
    )


# --- rejected requests (AC-1 to AC-3) ---

BAD_ESCAPES = {
    "high": "\ud800",
    "low": "\udc00",
    "wrong_order": "\ude00\ud83d",
    "last_high": "\udbff",
    "last_low": "\udfff",
}

AC1_CASES = {
    f"{name}-{position}": as_json({"prompt": prompt})
    for name, bad in BAD_ESCAPES.items()
    for position, prompt in (
        ("start", f"{bad}hi {MARK} x"),
        ("middle", f"hi {MARK} {bad} x"),
        ("end", f"hi {MARK} x{bad}"),
    )
}
AC1_CASES |= {
    "example_high": as_json({"prompt": "hi \ud800 x"}),
    "example_low": as_json({"prompt": "hi \udc00 x"}),
    "example_wrong_order": as_json({"prompt": "\ude00\ud83d"}),
    "only_a_surrogate": as_json({"prompt": "\ud800"}),
    "lone_high_before_valid_pair": as_json({"prompt": f"{MARK} \ud800\U0001f600"}),
    "lone_low_after_valid_pair": as_json({"prompt": f"{MARK} \U0001f600\udc00"}),
    "uppercase_escape": raw(b'{"prompt": "hi ' + MARK.encode() + b' \\uD800 x"}'),
    "last_duplicate_key_wins": raw(
        b'{"prompt": "hi", "prompt": "' + MARK.encode() + b' \\ud800"}'
    ),
}

AC2_CASES = {
    "raw_ed_a0_80": raw(prompt_bytes(b"\xed\xa0\x80")),
    "raw_ed_bf_bf": raw(prompt_bytes(b"\xed\xbf\xbf")),
    "raw_two_surrogates_not_joined": raw(prompt_bytes(b"\xed\xa0\xbd\xed\xb8\x80")),
    "raw_with_charset": raw(prompt_bytes(b"\xed\xa0\x80"), JSON_CHARSET),
    "utf16": raw(encoded(f"hi {MARK} \ud800", "utf-16")),
    "utf16_low": raw(encoded(f"\udc00 hi {MARK}", "utf-16")),
    "utf16_no_bom": raw(encoded(f"hi {MARK} \ud800", "utf-16-le")),
    "utf32": raw(encoded(f"hi {MARK} \ud800", "utf-32")),
    "utf32_low": raw(encoded(f"\udc00 hi {MARK}", "utf-32")),
}

AC3_CASES = {
    "intact_key_then_surrogate": as_json({"prompt": f"{MARK} {SECRET} \ud800"}),
    "surrogate_then_intact_key": as_json({"prompt": f"\udc00 {MARK} {SECRET}"}),
    "split_key": as_json({"prompt": f"{MARK} {SPLIT_KEY}"}),
    "intact_key_then_raw_bytes": raw(prompt_bytes(SECRET.encode() + b" \xed\xa0\x80")),
    "key_split_by_raw_bytes": raw(
        prompt_bytes(SECRET[:8].encode() + b"\xed\xa0\x80" + SECRET[8:].encode())
    ),
}

ALL_REJECTED = {
    f"{group}-{name}": kwargs
    for group, table in (("ac1", AC1_CASES), ("ac2", AC2_CASES), ("ac3", AC3_CASES))
    for name, kwargs in table.items()
}


def cases(table: dict):
    return pytest.mark.parametrize("kwargs", list(table.values()), ids=list(table))


def assert_fixed_422(response) -> None:
    assert response.status_code == 422
    assert response.json() == FIXED


def assert_rejected(kwargs: dict) -> None:
    before = provider.calls
    assert_fixed_422(client.post("/prompt", **kwargs))
    assert provider.calls == before


def assert_reply(kwargs: dict, prompt: str) -> None:
    """Allowed, one provider call, and the prompt reached it unchanged."""
    before = provider.calls
    response = client.post("/prompt", **kwargs)
    assert response.status_code == 200
    assert response.json() == {"decision": "allow", "reply": f"echo: {prompt}"}
    assert provider.calls == before + 1


PROMPT_PARTS = (MARK, SECRET, SECRET[:8], SECRET[8:], "hi ")


@cases(AC1_CASES)
def test_ac1_lone_or_misordered_surrogate_escape(kwargs):
    assert_fixed_422(client.post("/prompt", **kwargs))


@cases(AC2_CASES)
def test_ac2_raw_surrogate_bytes_and_utf16_utf32(kwargs):
    assert_fixed_422(client.post("/prompt", **kwargs))


@cases(AC3_CASES)
def test_ac3_secret_with_surrogate_is_422_not_403(kwargs):
    assert_fixed_422(client.post("/prompt", **kwargs))


@cases(ALL_REJECTED)
def test_ac4_no_provider_call_no_echo(kwargs):
    before = provider.calls
    response = client.post("/prompt", **kwargs)
    assert provider.calls == before
    assert_fixed_422(response)
    for part in PROMPT_PARTS:
        assert part not in response.text
        for name, value in response.headers.items():
            assert part.lower() not in name.lower()
            assert part not in value


@cases(ALL_REJECTED)
def test_ac5_no_app_logs_with_prompt_parts(kwargs, caplog):
    caplog.set_level(logging.DEBUG)
    assert_fixed_422(client.post("/prompt", **kwargs))

    # A surrogate itself, or one written out as escaped text or raw bytes.
    surrogate_text = re.compile(
        "[\ud800-\udfff]|\\\\ud[89a-f][0-9a-f]{2}|\\\\xed\\\\x[ab]", re.IGNORECASE
    )
    for record in caplog.records:
        if record.name.split(".")[0] in ("httpx", "httpcore"):
            continue
        # Formatted message and traceback, plus args and any `extra` fields.
        logged = logging.Formatter().format(record) + repr(record.__dict__)
        for part in PROMPT_PARTS:
            assert part not in logged, f"{record.name} logged part of the prompt"
        assert not surrogate_text.search(logged), f"{record.name} logged a surrogate"


# --- other invalid bytes stay 400 (AC-6) ---

AC6_CASES = {
    "ff": raw(prompt_bytes(b"\xff")),
    "ff_with_charset": raw(prompt_bytes(b"\xff"), JSON_CHARSET),
    "overlong_c0_80": raw(prompt_bytes(b"\xc0\x80")),
    "cut_off_ed_a0_before_text": raw(prompt_bytes(b"\xed\xa0")),
    "cut_off_ed_a0_before_quote": raw(b'{"prompt": "' + MARK.encode() + b'\xed\xa0"}'),
    "surrogate_then_ff": raw(prompt_bytes(b"\xed\xa0\x80 \xff")),
    "ff_then_surrogate": raw(prompt_bytes(b"\xff \xed\xa0\x80")),
}


@cases(AC6_CASES)
def test_ac6_other_invalid_bytes_still_400(kwargs):
    before = provider.calls
    response = client.post("/prompt", **kwargs)
    assert response.status_code == 400
    assert response.json() == PARSE_ERROR
    assert provider.calls == before


# --- valid text stays allowed (AC-7, AC-8) ---

HARMLESS = {
    "emoji": "\U0001f600",
    "nul": "a\u0000b",
    "ffff": "a\uffffb",
    "just_below_range": "a\ud7ffb",
    "just_above_range": "a\ue000b",
    "highest_code_point": "a\U0010ffffb",
    "literal_backslash_text": "\\ud800",
}


@pytest.mark.parametrize("prompt", list(HARMLESS.values()), ids=list(HARMLESS))
def test_ac7_valid_text_still_allowed_as_escapes(prompt):
    assert_reply(as_json({"prompt": prompt}), prompt)


@pytest.mark.parametrize("prompt", list(HARMLESS.values()), ids=list(HARMLESS))
def test_ac7_valid_text_still_allowed_as_utf8(prompt):
    assert_reply(raw(encoded(prompt, "utf-8")), prompt)


@pytest.mark.parametrize("encoding", ["utf-16", "utf-32", "utf-16-le", "utf-32-le"])
def test_ac7_utf16_and_utf32_bodies_still_allowed(encoding):
    prompt = "hi \U0001f600"
    assert_reply(raw(encoded(prompt, encoding)), prompt)


def test_ac7_only_the_parsed_prompt_is_checked_with_duplicate_keys():
    assert_reply(raw(b'{"prompt": "\\ud800", "prompt": "hi"}'), "hi")


AC8_CASES = {
    "escape": as_json({"prompt": "hi", "x": "\ud800"}),
    "escape_before_prompt": as_json({"x": "\udc00", "prompt": "hi"}),
    "nested": as_json({"prompt": "hi", "x": {"prompt": ["\ud800"]}}),
    "raw_bytes": raw(b'{"prompt": "hi", "x": "\xed\xa0\x80"}'),
}


@cases(AC8_CASES)
def test_ac8_surrogate_in_extra_field_ignored(kwargs):
    assert_reply(kwargs, "hi")


# --- generated prompts, speed, existing behaviour (AC-9 to AC-11) ---

pieces = st.one_of(
    st.characters(exclude_categories=()),
    st.characters(categories=("Cs",)),
    st.sampled_from([SECRET, SECRET[:8], SECRET[8:], "\\ud800", "\U0001f600"]),
)


@settings(deadline=None, max_examples=300)
@given(st.lists(pieces, max_size=10).map("".join))
@example("\ud83d\ude00")
@example("\ude00\ud83d")
@example(SECRET + "\ud800")
@example(SPLIT_KEY)
@example(SECRET)
def test_ac9_generated_prompts_never_500(prompt):
    kwargs = as_json({"prompt": prompt})
    # The parser joins an adjacent high and low escape, so judge the parsed string.
    parsed = json.loads(kwargs["content"])["prompt"]
    before = provider.calls
    response = client.post("/prompt", **kwargs)

    if SURROGATE.search(parsed):
        assert_fixed_422(response)
        assert provider.calls == before
    elif rule_id := check_prompt(parsed):
        assert response.status_code == 403
        assert response.json() == {"decision": "deny", "rule_id": rule_id}
        assert provider.calls == before
    else:
        assert response.status_code == 200
        assert response.json() == {"decision": "allow", "reply": f"echo: {parsed}"}
        assert provider.calls == before + 1


def test_ac10_one_mb_prompt_fast():
    kwargs = as_json({"prompt": "a" * (1_000_000 - 1) + "\ud800"})
    start = time.perf_counter()
    assert_rejected(kwargs)
    assert time.perf_counter() - start < 2.0


def test_ac11_existing_behaviour_kept():
    assert_denied(SECRET, "secret.aws_access_key")
    assert_allowed("hello")
