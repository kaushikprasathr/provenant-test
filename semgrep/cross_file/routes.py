"""Example for gateway.yml: the caller's text comes in here and reaches a log in helpers.py. Never run."""
from fastapi import APIRouter
from pydantic import BaseModel

from app.rules import check_prompt
from semgrep.cross_file.helpers import log_rule_id, log_text

router = APIRouter()


class In(BaseModel):
    text: str


@router.post("/a")
def logs_the_text(body: In):
    log_text(body.text)


@router.post("/b")
def logs_the_rule_id(body: In):
    log_rule_id(check_prompt(body.text))
