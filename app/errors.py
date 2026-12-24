"""App-wide error handlers."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


def _handle_request_validation_error(
    request: Request, exc: Exception
) -> JSONResponse:
    # `exc` holds the caller's input: never read, log or return anything from it.
    return JSONResponse(status_code=422, content={"error": "invalid_request"})


def _handle_response_validation_error(
    request: Request, exc: Exception
) -> JSONResponse:
    # `exc` holds the reply, which can contain the prompt: never read, log or return anything from it.
    logger.error("A reply does not match its description in app/replies.py")
    return JSONResponse(status_code=500, content={"error": "internal_error"})


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _handle_request_validation_error)
    app.add_exception_handler(ResponseValidationError, _handle_response_validation_error)
