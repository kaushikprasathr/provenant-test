"""App-wide error handlers."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


def _handle_request_validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # `exc` holds the caller's input: never read, log or return anything from it.
    return JSONResponse(status_code=422, content={"error": "invalid_request"})


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _handle_request_validation_error)
