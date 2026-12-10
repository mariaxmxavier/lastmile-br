"""HTTP helpers shared by every service router."""

from fastapi import Header, Request
from fastapi.responses import JSONResponse

DEMO_DRIVER_ID = 133


class ApiError(Exception):
    """Error returned to the client as the contracts' shared Error body.

    Args:
        status: HTTP status code.
        code: Machine-readable UPPER_SNAKE code.
        message: Human-readable pt-BR message.
    """

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


async def api_error_handler(_: Request, exc: ApiError) -> JSONResponse:
    """Render an ApiError as ``{code, message}``.

    Args:
        _: The request that raised the error; unused.
        exc: The ApiError to render.

    Returns:
        A JSON response with the error's status and the shared Error body.
    """
    return JSONResponse(
        status_code=exc.status, content={"code": exc.code, "message": exc.message}
    )


def current_driver(authorization: str | None = Header(default=None)) -> int:
    """Mock bearer auth: any non-empty token is the demo courier.

    Args:
        authorization: Raw ``Authorization`` header value, if sent.

    Returns:
        The demo courier id, ``DEMO_DRIVER_ID``.

    Raises:
        ApiError: 401 UNAUTHORIZED when the header is missing or empty.
    """
    token = ""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    if not token:
        raise ApiError(401, "UNAUTHORIZED", "Token de acesso ausente ou inválido.")
    return DEMO_DRIVER_ID
