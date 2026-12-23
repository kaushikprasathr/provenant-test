"""Brief 2026-12-23-safe-validation-errors: malformed requests never echo input."""
import json
import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import BaseModel

from tests.helpers import SECRET, assert_allowed, assert_denied, client, provider

FIXED = {"error": "invalid_request"}
SSN = "123" + "-45-" + "6789"  # fake, built from parts

JSON = "application/json"
TEXT = "text/plain"
FORM = "application/x-www-form-urlencoded"


def raw(body: bytes, content_type: str | None = None) -> dict:
    """Keyword arguments for a raw POST; no content type header when None."""
    kwargs: dict = {"content": body}
    if content_type is not None:
        kwargs["headers"] = {"content-type": content_type}
    return kwargs


def as_json(value) -> dict:
    # json.dumps writes NaN literally and lone surrogates as \udXXX escapes.
    return raw(json.dumps(value).encode("ascii"), JSON)


AC1_CASES = {
    "misspelled": as_json({"promt": SSN}),
    "value_as_field_name": as_json({SSN: 1}),
    "secret_misspelled": as_json({"promt": SECRET}),
    "secret_as_field_name": as_json({SECRET: 1}),
    "empty_object": as_json({}),
    "wrong_case": as_json({"Prompt": SSN}),
    "trailing_space": as_json({"prompt ": SSN}),
    "nested_under_other_key": as_json({"zz_extra_field": {"prompt": SSN}}),
}
AC2_CASES = {
    "list": as_json({"prompt": [SSN]}),
    "object": as_json({"prompt": {"a": SSN}}),
    "object_named_field": as_json({"prompt": {"zz_nested_field": SSN}}),
    "secret_list": as_json({"prompt": [SECRET]}),
    "secret_object": as_json({"prompt": {"zz_nested_field": SECRET}}),
    "number": as_json({"prompt": 123456789}),
    "null": as_json({"prompt": None, "zz_extra_field": SSN}),
}
AC3_CASES = {
    "string": as_json(SSN),
    "list": as_json([SSN]),
    "list_of_objects": as_json([{"prompt": SSN}]),
    "null": as_json(None),
}
AC4_CASES = {
    "text_plain": raw(json.dumps({"prompt": SSN}).encode(), TEXT),
    "form": {"data": {"prompt": SSN}},
}
AC5_CASES = {
    "broken_json": raw(b'{"prompt": "' + SSN.encode(), JSON),
    "trailing_garbage": raw(b'{"prompt": "hello"} ' + SSN.encode(), JSON),
    "empty_no_content_type": {},
    "empty_json_content_type": raw(b"", JSON),
}
NOT_UTF8 = SSN.encode() + b"\xff\xfe"
AC6_CASES = {
    "nan": raw(b'{"prompt": NaN}', JSON),
    "infinity": raw(b'{"prompt": Infinity}', JSON),
    "negative_infinity": raw(b'{"prompt": -Infinity}', JSON),
    "nan_beside_missing_prompt": as_json({"promt": SSN, "zz_extra_field": float("nan")}),
    "surrogate_in_list": raw(
        b'{"prompt": ["' + SSN.encode() + b'\\ud800"]}', JSON
    ),
    "surrogate_as_field_name": as_json({SSN + "\ud800": 1}),
    "not_utf8_text_plain": raw(NOT_UTF8, TEXT),
    "not_utf8_form": raw(NOT_UTF8, FORM),
    "not_utf8_no_content_type": raw(NOT_UTF8),
    "not_utf8_octet_stream": raw(NOT_UTF8, "application/octet-stream"),
}

ALL_MALFORMED = {
    f"{group}-{name}": kwargs
    for group, cases in (
        ("ac1", AC1_CASES),
        ("ac2", AC2_CASES),
        ("ac3", AC3_CASES),
        ("ac4", AC4_CASES),
        ("ac5", AC5_CASES),
        ("ac6", AC6_CASES),
    )
    for name, kwargs in cases.items()
}


def cases(table: dict):
    return pytest.mark.parametrize("kwargs", list(table.values()), ids=list(table))


def assert_fixed_422(response) -> None:
    assert response.status_code == 422
    assert response.json() == FIXED


def assert_not_echoed(response) -> None:
    for sensitive in (SSN, SECRET):
        assert sensitive not in response.text
        for name, value in response.headers.items():
            assert sensitive.lower() not in name.lower()
            assert sensitive not in value


@cases(AC1_CASES)
def test_ac1_missing_or_misspelled_prompt(kwargs):
    assert_fixed_422(client.post("/prompt", **kwargs))


any_text = st.text(alphabet=st.characters(exclude_categories=()), max_size=20)
any_json = st.recursive(
    st.none() | st.booleans() | st.integers() | st.floats() | any_text,
    lambda inner: st.lists(inner, max_size=3)
    | st.dictionaries(any_text, inner, max_size=3),
    max_leaves=8,
)


@settings(deadline=None, max_examples=150)
@given(st.dictionaries(any_text.filter(lambda k: k != "prompt"), any_json, max_size=4))
def test_ac1_random_field_names_never_echoed(body):
    before = provider.calls
    assert_fixed_422(client.post("/prompt", **as_json(body)))
    assert provider.calls == before


@cases(AC2_CASES)
def test_ac2_wrong_type_prompt(kwargs):
    assert_fixed_422(client.post("/prompt", **kwargs))


@cases(AC3_CASES)
def test_ac3_body_not_an_object(kwargs):
    assert_fixed_422(client.post("/prompt", **kwargs))


@cases(AC4_CASES)
def test_ac4_text_plain_and_form_body(kwargs):
    assert_fixed_422(client.post("/prompt", **kwargs))


@cases(AC5_CASES)
def test_ac5_broken_json_and_empty_body(kwargs):
    assert_fixed_422(client.post("/prompt", **kwargs))


@cases(AC6_CASES)
def test_ac6_unserialisable_input_returns_422_not_500(kwargs):
    assert_fixed_422(client.post("/prompt", **kwargs))


@cases(ALL_MALFORMED)
def test_ac7_no_leak_and_no_provider_call(kwargs):
    before = provider.calls
    response = client.post("/prompt", **kwargs)
    assert response.status_code == 422
    assert_not_echoed(response)
    assert provider.calls == before


@cases(ALL_MALFORMED)
def test_ac8_app_emits_no_logs_with_body_parts(kwargs, caplog):
    caplog.set_level(logging.DEBUG)
    response = client.post("/prompt", **kwargs)
    assert response.status_code == 422

    forbidden = (
        SSN,
        SECRET,
        "promt",
        "prompt",
        "Prompt",
        "zz_nested_field",
        "zz_extra_field",
    )
    for record in caplog.records:
        if record.name.split(".")[0] in ("httpx", "httpcore"):
            continue
        # Formatted message and traceback, plus args and any `extra` fields.
        logged = logging.Formatter().format(record) + repr(record.__dict__)
        for part in forbidden:
            assert part not in logged, f"{record.name} logged part of the body"


def make_other_app() -> TestClient:
    from app.errors import register_error_handlers

    other = FastAPI()
    register_error_handlers(other)

    class Item(BaseModel):
        name: str

    @other.post("/items/{item_id}")
    def create_item(item_id: int, q: int, item: Item):
        return {"item_id": item_id, "q": q, "name": item.name}

    return TestClient(other)


@pytest.mark.parametrize(
    "url, body",
    [
        ("/items/1?q=2", {"name": [SSN]}),
        ("/items/1?q=2", {SSN: 1}),
        ("/items/1?q=" + SSN, {"name": "ok"}),
        ("/items/1", {"name": "ok"}),
        ("/items/" + SSN + "?q=2", {"name": "ok"}),
    ],
    ids=["body_type", "body_field_name", "query", "missing_query", "path"],
)
def test_ac9_handler_applies_to_any_app(url, body):
    response = make_other_app().post(url, json=body)
    assert_fixed_422(response)
    assert_not_echoed(response)


def test_ac9_valid_request_on_other_app_still_works():
    response = make_other_app().post("/items/1?q=2", json={"name": "ok"})
    assert response.status_code == 200
    assert response.json() == {"item_id": 1, "q": 2, "name": "ok"}


@pytest.mark.parametrize("prompt", ["hello", ""], ids=["harmless", "empty"])
def test_ac10_valid_prompt_allowed(prompt):
    assert_allowed(prompt)


def test_ac10_extra_field_ignored():
    before = provider.calls
    response = client.post("/prompt", json={"prompt": "hello", "extra": "x"})
    assert response.status_code == 200
    assert response.json()["decision"] == "allow"
    assert provider.calls == before + 1


def test_ac10_rule_match_still_denied():
    assert_denied(SECRET, "secret.aws_access_key")


@pytest.mark.parametrize(
    "body, content_type",
    [
        (b'{"prompt": "\xff"}', JSON),
        (NOT_UTF8, JSON),
        (b'{"prompt": "\xff"}', "application/json; charset=utf-8"),
    ],
    ids=["inside_string", "after_text", "with_charset"],
)
def test_ac11_non_utf8_json_still_400(body, content_type):
    before = provider.calls
    response = client.post("/prompt", **raw(body, content_type))
    assert response.status_code == 400
    assert response.json() == {"detail": "There was an error parsing the body"}
    assert provider.calls == before


def test_ac11_unknown_path_still_404():
    response = client.post("/nope", json={"prompt": "hello"})
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


def test_ac11_wrong_method_still_405():
    response = client.get("/prompt")
    assert response.status_code == 405
    assert response.json() == {"detail": "Method Not Allowed"}
