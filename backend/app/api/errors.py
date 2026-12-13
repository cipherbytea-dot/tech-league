"""Galat API berkode dan amplop respons sesuai kontrak §5.13."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class ApiError(Exception):
    """Galat yang sudah dipetakan ke status HTTP dan kode kontrak."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details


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


def install_error_handlers(app: FastAPI) -> None:
    """Pasang handler galat aplikasi, validasi, dan HTTP bawaan."""

    @app.exception_handler(ApiError)
    async def _api_error(request: Request, error: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=error.status_code,
            content=error_body(error.code, error.message, request, error.details),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
        details = {"fields": _field_errors(error)}
        return JSONResponse(
            status_code=400,
            content=error_body(
                "VALIDATION_ERROR",
                "Data permintaan tidak valid.",
                request,
                details,
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, error: StarletteHTTPException) -> JSONResponse:
        code = {
            401: "UNAUTHENTICATED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            405: "METHOD_NOT_ALLOWED",
        }.get(error.status_code, "INTERNAL")
        return JSONResponse(
            status_code=error.status_code,
            content=error_body(code, str(error.detail), request),
        )


def _field_errors(error: RequestValidationError) -> list[dict[str, Any]]:
    fields: list[dict[str, Any]] = []
    for item in error.errors():
        location = [str(part) for part in item.get("loc", [])]
        fields.append({"loc": location, "message": item.get("msg", "")})
    return fields
