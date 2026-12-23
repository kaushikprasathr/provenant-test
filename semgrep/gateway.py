"""Examples for gateway.yml. Never imported or run.

`ruleid` marks a line the rule must flag; `ok` marks a line it must leave alone.
"""
import logging
from pathlib import Path

import httpx
from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.provider import ProviderStub
from app.rules import check_prompt

router = APIRouter()
logger = logging.getLogger(__name__)
provider = ProviderStub()


class In(BaseModel):
    text: str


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
