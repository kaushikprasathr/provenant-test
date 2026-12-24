"""The exact bodies the API can send. Extra fields are forbidden, so a prompt can't slip into a reply unnoticed."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


class _Reply(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Allowed(_Reply):
    decision: Literal["allow"]
    reply: str


class Denied(_Reply):
    decision: Literal["deny"]
    rule_id: str


class UnreadableBody(_Reply):
    detail: str


class InvalidRequest(_Reply):
    error: Literal["invalid_request"]


# Replies any endpoint can give, for the API description.
COMMON: dict[int | str, dict[str, Any]] = {
    400: {"model": UnreadableBody, "description": "The request body could not be read"},
    422: {"model": InvalidRequest, "description": "The request is not valid"},
}
