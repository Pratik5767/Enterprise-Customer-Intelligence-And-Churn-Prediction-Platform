import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.api.responses import fail
from src.campaigns.service import CampaignError

log = logging.getLogger("churn_api")



HTTP_CODES = {
    400: "bad_request", 
    401: "unauthorized", 
    403: "forbidden", 
    404: "not_found",
    405: "method_not_allowed", 
    409: "conflict", 
    413: "payload_too_large",
    415: "unsupported_media_type", 
    422: "validation_error", 
    503: "service_unavailable"
}


class ApiError(Exception):
    """A request problem with an explicit status code and machine-readable code."""

    def __init__(self, status_code: int, code: str, message: str, details=None):
        super().__init__(message)
        self.status_code, self.code, self.message, self.details = status_code, code, message, details


class ServiceUnavailable(Exception):
    """The model or its artifacts are not ready (train first)."""


def _json(status: int, code: str, message: str, details=None, headers=None) -> JSONResponse:
    return JSONResponse(status_code=status, content=fail(code, message, details), headers=headers)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api(request: Request, exc: ApiError):
        return _json(exc.status_code, exc.code, exc.message, exc.details)

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException):
        return _json(
            exc.status_code, HTTP_CODES.get(exc.status_code, f"http_{exc.status_code}"),
            str(exc.detail), headers=getattr(exc, "headers", None)
        )

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        details = [
            {"field": ".".join(str(p) for p in e["loc"] if p != "body"), "message": e["msg"]}
            for e in exc.errors()
        ]
        return _json(422, "validation_error", "The request is not valid. See 'details'.", details)

    @app.exception_handler(CampaignError)
    async def _campaign(request: Request, exc: CampaignError):
        message = str(exc)
        conflict = "already" in message
        return _json(
            409 if conflict else 400,
            "campaign_conflict" if conflict else "campaign_rule_violation", message
        )

    @app.exception_handler(ServiceUnavailable)
    async def _unavailable(request: Request, exc: ServiceUnavailable):
        return _json(503, "service_unavailable", str(exc))

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception):
        log.exception("Unhandled error on %s %s", request.method, request.url.path)
        return _json(500, "internal_error", "Something went wrong on our side. The error has been logged.")

    