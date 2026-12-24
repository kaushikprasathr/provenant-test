"""Tiny AI gateway: receives a prompt and forwards it to a provider."""
import re
from typing import Annotated

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import AfterValidator, BaseModel

from app.errors import register_error_handlers
from app.provider import ProviderStub
from app.replies import COMMON, Allowed, Denied
from app.rules import check_prompt

app = FastAPI(responses=COMMON)
register_error_handlers(app)
provider = ProviderStub()


_SURROGATE = re.compile("[\ud800-\udfff]")


def _reject_surrogates(value: str) -> str:
    # A lone surrogate is not valid text. The message is constant: never include the prompt.
    if _SURROGATE.search(value):
        raise ValueError("invalid prompt")
    return value


class PromptIn(BaseModel):
    prompt: Annotated[str, AfterValidator(_reject_surrogates)]


@app.post(
    "/prompt",
    response_model=Allowed,
    responses={403: {"model": Denied, "description": "Denied: a rule matched the prompt"}},
)
def send_prompt(body: PromptIn):
    rule_id = check_prompt(body.prompt)
    if rule_id:
        return JSONResponse(status_code=403, content={"decision": "deny", "rule_id": rule_id})
    reply = provider.complete(body.prompt)
    return {"decision": "allow", "reply": reply}
