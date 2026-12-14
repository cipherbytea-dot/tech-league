"""Galat API berkode dan amplop respons sesuai kontrak §5.13."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("telisik.api")

INTERNAL_MESSAGE = "Terjadi galat pada server. Sertakan request_id saat melapor."


class ApiError(Exception):
    """Galat yang sudah dipetakan ke status HTTP dan kode kontrak."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        details: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        self.headers = headers


def error_body(
    code: str,
    message: str,
    request: Request,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Bentuk amplop galat yang sama untuk semua jalur."""
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": getattr(request.state, "request_id", None),
        }
    }


def _with_request_id(response: JSONResponse, request: Request) -> JSONResponse:
    """Pastikan korelasi tetap ada walau galat lolos di luar middleware biasa."""
    request_id = getattr(request.state, "request_id", None)
    if request_id:
        response.headers["X-Request-ID"] = request_id
    return response


def install_error_handlers(app: FastAPI) -> None:
    """Pasang handler galat aplikasi, validasi, HTTP bawaan, dan galat tak terduga."""

    @app.exception_handler(ApiError)
    async def _api_error(request: Request, error: ApiError) -> JSONResponse:
        response = JSONResponse(
            status_code=error.status_code,
            content=error_body(error.code, error.message, request, error.details),
            headers=error.headers,
        )
        return _with_request_id(response, request)

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
        details = {"fields": _field_errors(error)}
        response = JSONResponse(
            status_code=400,
            content=error_body(
                "VALIDATION_ERROR",
                "Data permintaan tidak valid.",
                request,
                details,
            ),
        )
        return _with_request_id(response, request)

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, error: StarletteHTTPException) -> JSONResponse:
        code = {
            401: "UNAUTHENTICATED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            405: "METHOD_NOT_ALLOWED",
        }.get(error.status_code, "INTERNAL")
        response = JSONResponse(
            status_code=error.status_code,
            content=error_body(code, str(error.detail), request),
        )
        return _with_request_id(response, request)

    @app.exception_handler(Exception)
    async def _unhandled_error(request: Request, error: Exception) -> JSONResponse:
        # Log hanya jejak dan metadata permintaan; isi proposal tidak pernah masuk.
        logger.exception(
            "galat tak tertangani %s pada %s %s (request_id=%s)",
            type(error).__name__,
            request.method,
            request.url.path,
            getattr(request.state, "request_id", None),
        )
        response = JSONResponse(
            status_code=500,
            content=error_body("INTERNAL", INTERNAL_MESSAGE, request),
        )
        return _with_request_id(response, request)


def _field_errors(error: RequestValidationError) -> list[dict[str, Any]]:
    fields: list[dict[str, Any]] = []
    for item in error.errors():
        location = [str(part) for part in item.get("loc", [])]
        fields.append({"loc": location, "message": item.get("msg", "")})
    return fields
