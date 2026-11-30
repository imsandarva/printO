"""JSON replies. The sentence in ``message`` is what a person should read."""

from fastapi.responses import JSONResponse


def succeed(payload: dict, status: int = 200) -> JSONResponse:
    return JSONResponse({"ok": True, **payload}, status_code=status)


def fail(message: str, status: int, reason: str = "") -> JSONResponse:
    body = {"ok": False, "message": message}
    if reason:
        body["reason"] = reason
    return JSONResponse(body, status_code=status)
