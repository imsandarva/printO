"""Phones probe these paths after joining wifi. Empty answers tell them the link is usable without opening a sign-in page."""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, Response

_APPLE = "<HTML><HEAD><TITLE>Success</TITLE></HEAD><BODY>Success</BODY></HTML>"

router = APIRouter()


@router.get("/generate_204")
@router.get("/gen_204")
def android_check() -> Response:
    return Response(status_code=204)


@router.get("/hotspot-detect.html")
def apple_check() -> HTMLResponse:
    return HTMLResponse(_APPLE, media_type="text/html; charset=utf-8", headers={"Cache-Control": "no-store"})