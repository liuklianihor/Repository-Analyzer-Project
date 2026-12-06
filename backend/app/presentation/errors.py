from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.exceptions import DomainError, RateLimitExceededError

STATUS = {
    "not_found": 404,
    "github_not_found": 404,
    "forbidden": 403,
    "unauthorized": 401,
    "validation_error": 422,
    "conflict": 409,
    "github_unauthorized": 400,
    "rate_limit": 429,
    "github_error": 502,
}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        body = {"code": exc.code, "message": exc.message}
        headers = {}
        if isinstance(exc, RateLimitExceededError):
            body["reset_at"] = exc.reset_at.isoformat()
        if exc.code == "unauthorized":
            headers["WWW-Authenticate"] = "Bearer"
        return JSONResponse({"error": body}, status_code=STATUS.get(exc.code, 400), headers=headers)
