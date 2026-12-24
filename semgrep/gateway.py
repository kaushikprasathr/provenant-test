"""Examples for gateway.yml. Never imported or run.

`ruleid` marks a line the rule must flag; `ok` marks a line it must leave alone.
"""
import asyncio
import logging
import os
from functools import partial
from pathlib import Path

import anyio
import httpx
from fastapi import APIRouter, BackgroundTasks, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from app.provider import ProviderStub
from app.rules import check_prompt

router = APIRouter()
logger = logging.getLogger(__name__)
provider = ProviderStub()
PACKS_DIR = Path("packs")
catalog = {"base": "packs/base.json"}


class In(BaseModel):
    text: str
    system: str = ""
    strict: bool = True


@router.post("/a")
def called_without_check(body: In):
    # ruleid: provider-before-check
    return provider.complete(body.text)


@router.post("/b")
def called_before_check(body: In):
    # ruleid: provider-before-check
    reply = provider.complete(body.text)
    if check_prompt(body.text):
        return "denied"
    return reply


@router.post("/c")
def checked_first(body: In):
    if check_prompt(body.text):
        return "denied"
    # ok: provider-before-check
    return provider.complete(body.text)


@router.post("/d")
async def logs_the_text(body: In):
    message = f"got {body.text.strip()}"
    # ruleid: caller-input-to-risky-place
    logger.warning(message)


@router.post("/e")
def logs_the_rule_id(body: In):
    rule_id = check_prompt(body.text)
    # ok: caller-input-to-risky-place
    logger.info("denied by %s", rule_id)


@router.post("/f")
def path_from_caller(body: In):
    # ruleid: caller-input-to-risky-place
    return Path("packs/" + body.text).read_text()


@router.post("/g")
def fixed_path(body: In):
    # ok: caller-input-to-risky-place
    return Path("packs/base.json").read_text()


@router.post("/h")
def url_from_caller(body: In):
    # ruleid: caller-input-to-risky-place
    return httpx.get(body.text, timeout=5).text


@router.post("/i")
def fixed_url(body: In):
    # ok: caller-input-to-risky-place
    return httpx.post("https://provider.example", json={"p": body.text}, timeout=5).text


@router.post("/j")
def html_from_caller(body: In):
    # ruleid: caller-input-to-risky-place
    return HTMLResponse(f"<p>{body.text}</p>")


@router.post("/k")
def result_ignored(body: In):
    check_prompt(body.text)
    # ruleid: provider-before-check
    return provider.complete(body.text)


@router.post("/l")
def other_value_checked(body: In):
    if check_prompt(body.system):
        return "denied"
    # ruleid: provider-before-check
    return provider.complete(body.text)


@router.post("/m")
async def unchecked_in_thread(body: In):
    # ruleid: provider-before-check
    return await run_in_threadpool(provider.complete, body.text)


@router.post("/n")
def checked_with_a_name(body: In):
    rule_id = check_prompt(body.text)
    if rule_id:
        return {"rule_id": rule_id}
    # ok: provider-before-check
    reply = provider.complete(body.text)
    return reply


@router.post("/o")
def checked_against_none(body: In):
    if (rule_id := check_prompt(body.text)) is not None:
        return {"rule_id": rule_id}
    # ok: provider-before-check
    return provider.complete(body.text)


@router.post("/p")
def noticed_but_not_blocked(body: In):
    if check_prompt(body.text):
        logger.info("found something")
    # ruleid: provider-before-check
    return provider.complete(body.text)


@router.post("/q")
def path_joined_with_slash(body: In):
    # ruleid: caller-input-to-risky-place
    return (PACKS_DIR / body.text).read_text()


@router.post("/r")
def path_joined(body: In):
    # ruleid: caller-input-to-risky-place
    return PACKS_DIR.joinpath(body.text).read_text()


@router.post("/s")
def path_joined_with_os(body: In):
    # ruleid: caller-input-to-risky-place
    return os.path.join("packs", body.text)


@router.post("/t")
def file_from_caller(body: In):
    # ruleid: caller-input-to-risky-place
    return FileResponse(body.text)


@router.post("/u")
def url_as_second_argument(body: In):
    # ruleid: caller-input-to-risky-place
    return httpx.request("GET", body.text, timeout=5).text


@router.post("/v")
def url_by_name(body: In):
    # ruleid: caller-input-to-risky-place
    return httpx.get(timeout=5, url=body.text).text


@router.get("/w")
def no_type_hint(q):
    # ruleid: caller-input-to-risky-place
    logger.warning(q)


@router.get("/x")
def with_default(q: str = ""):
    # ruleid: caller-input-to-risky-place
    logger.warning(q)


@router.post("/y")
def chosen_from_a_list(body: In):
    # ok: caller-input-to-risky-place
    return catalog.get(body.text)


@router.post("/z")
def check_is_backwards(body: In):
    if check_prompt(body.text) is None:
        return "allowed"
    # ruleid: provider-before-check
    return provider.complete(body.text)


@router.post("/z")
def check_is_negated(body: In):
    if not check_prompt(body.text):
        return "allowed"
    # ruleid: provider-before-check
    return provider.complete(body.text)


@router.post("/z")
def caller_can_switch_it_off(body: In):
    if check_prompt(body.text) and body.strict:
        return "denied"
    # ruleid: provider-before-check
    return provider.complete(body.text)


@router.post("/z")
def called_when_denied(body: In):
    if check_prompt(body.text):
        # ruleid: provider-in-deny-branch
        return provider.complete(body.text)
    return "ok"


@router.post("/z")
def called_when_denied_by_name(body: In):
    rule_id = check_prompt(body.text)
    if rule_id:
        # ruleid: provider-in-deny-branch
        reply = provider.complete(body.text)
        return reply
    return "ok"


@router.post("/z")
def called_in_else(body: In):
    if check_prompt(body.text):
        return "denied"
    else:
        # ok: provider-before-check, provider-in-deny-branch
        return provider.complete(body.text)


@router.post("/z")
def walrus_check(body: In):
    if rule_id := check_prompt(body.text):
        return rule_id
    # ok: provider-before-check
    return provider.complete(body.text)


@router.post("/z")
def name_is_not_none(body: In):
    rule_id = check_prompt(body.text)
    if rule_id is not None:
        return rule_id
    # ok: provider-before-check
    return provider.complete(body.text)


@router.post("/z")
async def unchecked_to_thread(body: In):
    # ruleid: provider-before-check
    return await asyncio.to_thread(provider.complete, body.text)


@router.post("/z")
def prints(body: In):
    # ruleid: caller-input-to-risky-place
    print(body.text)


@router.post("/z")
def opens(body: In):
    # ruleid: caller-input-to-risky-place
    return open(body.text).read()


@router.post("/z")
def streams(body: In):
    # ruleid: caller-input-to-risky-place
    return httpx.stream("GET", body.text, timeout=5)


@router.post("/z")
def logs_direct(body: In):
    # ruleid: caller-input-to-risky-place
    logging.warning(body.text)


@router.post("/z")
def logs_get_logger(body: In):
    # ruleid: caller-input-to-risky-place
    logging.getLogger("app").info(body.text)


@router.post("/z")
def html_response(body: In):
    # ruleid: caller-input-to-risky-place
    return Response(content=body.text, media_type="text/html")


@router.get("/z")
def untyped_default(q=""):
    # ruleid: caller-input-to-risky-place
    logger.warning(q)


@router.get("/z", response_class=HTMLResponse)
def html_by_decorator(q: str):
    # ruleid: caller-input-to-risky-place
    return f"<p>{q}</p>"


@router.get("/z", response_class=HTMLResponse)
def fixed_html_by_decorator(q: str):
    # ok: caller-input-to-risky-place
    return "<p>hello</p>"


def write_to_log(text: str):
    # ruleid: caller-input-to-risky-place
    logger.warning(text)


@router.post("/z")
def logs_through_a_helper(body: In):
    write_to_log(body.text)


def write_rule_id(rule_id: str):
    # ok: caller-input-to-risky-place
    logger.warning(rule_id)


@router.post("/z")
def logs_the_rule_id_through_a_helper(body: In):
    write_rule_id(check_prompt(body.text))


def ask_provider(text: str):
    # ruleid: provider-outside-route
    return provider.complete(text)


async def ask_provider_in_thread(text: str):
    # ruleid: provider-outside-route
    return await run_in_threadpool(provider.complete, text)


@router.post("/z")
def asks_in_the_route(body: In):
    if check_prompt(body.text):
        return "denied"
    # ok: provider-outside-route
    return provider.complete(body.text)


async def ask_provider_with_anyio(text: str):
    # ruleid: provider-outside-route
    return await anyio.to_thread.run_sync(provider.complete, text)


async def ask_provider_in_executor(text: str):
    # ruleid: provider-outside-route
    return await asyncio.get_running_loop().run_in_executor(None, provider.complete, text)


def ask_provider_later(tasks: BackgroundTasks, text: str):
    # ruleid: provider-outside-route
    tasks.add_task(provider.complete, text)


def ask_provider_by_another_name(text: str):
    # ruleid: provider-outside-route
    send = provider.complete
    return send(text)


@router.post("/z")
def partial_in_the_route(body: In):
    # ruleid: provider-passed-around
    return partial(provider.complete, body.text)()


@router.post("/z")
def later_in_the_route(body: In, tasks: BackgroundTasks):
    # ruleid: provider-passed-around
    tasks.add_task(provider.complete, body.text)


@router.post("/z")
def another_name_in_the_route(body: In):
    # ruleid: provider-passed-around
    send = provider.complete
    return send(body.text)


@router.post("/z")
async def checked_then_in_thread(body: In):
    if check_prompt(body.text):
        return "denied"
    # ok: provider-passed-around, provider-outside-route, provider-before-check
    return await run_in_threadpool(provider.complete, body.text)


@router.post("/z")
async def checked_then_to_thread(body: In):
    if check_prompt(body.text):
        return "denied"
    # ok: provider-passed-around, provider-outside-route, provider-before-check
    return await asyncio.to_thread(provider.complete, body.text)


@router.post("/z")
def unchecked_by_keyword(body: In):
    # ruleid: provider-passed-around
    return provider.complete(prompt=body.text)


@router.post("/z")
async def unchecked_by_keyword_in_thread(body: In):
    # ruleid: provider-passed-around
    return await run_in_threadpool(provider.complete, prompt=body.text)


@router.post("/z")
async def unchecked_by_keyword_to_thread(body: In):
    # ruleid: provider-passed-around
    return await asyncio.to_thread(provider.complete, prompt=body.text)


@router.post("/z")
def unchecked_by_dict(body: In):
    # ruleid: provider-before-check
    return provider.complete(**{"prompt": body.text})


@router.post("/z")
def unchecked_by_list(body: In):
    # ruleid: provider-before-check
    return provider.complete(*[body.text])
