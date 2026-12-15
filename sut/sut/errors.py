from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from sut.schemas import ErrorDetail, ErrorResponse

TOKEN_ERRORS = {
    401: {
        "model": ErrorResponse,
        "description": (
            "missing_token: Bearer header missing or malformed. "
            "invalid_token: token invalid or revoked."
        ),
        "headers": {"WWW-Authenticate": {"schema": {"type": "string", "const": "Bearer"}}},
    }
}


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, headers: dict[str, str] | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.headers = headers


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(Exception)
    async def internal_error(request: Request, exc: Exception):
        return JSONResponse({"error": {"code": "internal_error"}}, status_code=500)

    @app.exception_handler(ApiError)
    async def business_error(request: Request, exc: ApiError):
        body = ErrorResponse(error=ErrorDetail(code=exc.code, message=str(exc)))
        return JSONResponse(body.model_dump(), status_code=exc.status, headers=exc.headers)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        codes = {404: "not_found", 405: "method_not_allowed"}
        body = ErrorResponse(
            error=ErrorDetail(
                code=codes.get(exc.status_code, "http_error"), message=str(exc.detail)
            )
        )
        return JSONResponse(body.model_dump(), status_code=exc.status_code, headers=exc.headers)
