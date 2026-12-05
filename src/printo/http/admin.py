"""The shop side. These routes exist only for the laptop at the counter."""

import asyncio
from pathlib import Path

from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from printo.domain.job import Job
from printo.errors import UserError
from printo.http.respond import succeed
from printo.http.upload import blocks
from printo.messages import not_found, present, restored, running
from printo.services.notice import describe

router = APIRouter(prefix="/admin")


class PrintBody(BaseModel):
    pages: str = "all"
    copies: int = 1
    fit: int = 100
    rotations: dict[str, int] | None = None
    landscape: bool = False
    echo: list[int] | None = None


class PairBody(BaseModel):
    ids: list[str]


class RotateBody(BaseModel):
    target: str
    index: int | None = None
    angle: int | None = None


class NoticeBody(BaseModel):
    tried: int = 0
    imported: int = 0
    video: int = 0
    audio: int = 0
    other: int = 0
    folders: int = 0
    problems: list[str] = Field(default_factory=list)
    full: bool = False


@router.get("/health")
def health() -> object:
    return succeed({"message": running()})


@router.post("/imports")
async def import_file(request: Request, file: UploadFile = File(...)) -> object:
    job = await request.app.state.ctx.paste.receive(file.filename or "file", blocks(file))
    return succeed({"job": present(job)}, 201)


@router.post("/imports/clipboard")
async def import_clipboard(request: Request) -> object:
    notice = await request.app.state.ctx.paste.from_clipboard()
    return succeed({"notice": notice})


@router.post("/imports/notice")
def import_notice(body: NoticeBody) -> object:
    notice = describe(body.tried, body.imported, body.video, body.audio, body.other, body.folders, body.problems, body.full)
    return succeed({"notice": notice})


@router.get("/printer")
def printer(request: Request) -> object:
    status = request.app.state.ctx.cups.status()
    return succeed({"name": status.name, "state": status.state, "message": status.summary})


@router.get("/jobs")
def list_jobs(request: Request, status: str | None = None, trashed: bool = False) -> object:
    jobs = request.app.state.ctx.jobs.matching(status, placed="trash" if trashed else "counter")
    return succeed({"jobs": [present(job) for job in jobs], "max_copies": request.app.state.ctx.settings.max_copies})


@router.get("/jobs/{job_id}")
def one_job(request: Request, job_id: str) -> object:
    job = _job(request, job_id)
    return succeed({"job": present(job)})


@router.get("/jobs/{job_id}/file")
def download(request: Request, job_id: str) -> FileResponse:
    job = _job(request, job_id)
    path = request.app.state.ctx.files.document(job.id)
    if not job.page_count or not path.is_file():
        raise UserError(not_found(), 404)
    return FileResponse(path, media_type="application/pdf", filename=_download_name(job.original_name))


@router.get("/jobs/{job_id}/previews")
def previews(request: Request, job_id: str) -> object:
    job = _job(request, job_id)
    if not job.page_count:
        raise UserError(not_found(), 404)
    # This number changes while the pictures are made, so it must not be cached.
    body = succeed(request.app.state.ctx.pictures.status(job.id, job.page_count))
    body.headers["Cache-Control"] = "no-store"
    return body


@router.get("/jobs/{job_id}/previews/{page}")
def preview_page(request: Request, job_id: str, page: int, v: str = "") -> FileResponse:
    job = _job(request, job_id)
    path = request.app.state.ctx.pictures.image(job.id, page, v)
    # The address includes the revision, so the browser can keep this picture for good.
    return FileResponse(path, media_type="image/jpeg", headers={
        "Cache-Control": "public, max-age=31536000, immutable",
        "ETag": f'"{v}-{page}"',
    })


@router.post("/citizenship")
def citizenship(request: Request, body: PairBody) -> object:
    job = request.app.state.ctx.citizenship.pair(body.ids)
    return succeed({"job": present(job)})


@router.get("/jobs/{job_id}/pair")
def pair_meta(request: Request, job_id: str) -> object:
    meta = request.app.state.ctx.rotation.meta(job_id)
    return succeed(meta)


@router.post("/jobs/{job_id}/rotate")
async def rotate_job(request: Request, job_id: str, body: RotateBody) -> object:
    payload = body.model_dump(exclude_none=True)
    result = await asyncio.to_thread(request.app.state.ctx.rotation.rotate, job_id, payload)
    return succeed(result)


@router.post("/jobs/{job_id}/print")
async def print_job(request: Request, job_id: str, body: PrintBody) -> object:
    job = await request.app.state.ctx.printing.print_job(job_id, body.pages, body.copies, body.fit, body.rotations, body.landscape, body.echo)
    return succeed({"job": present(job)})


@router.post("/jobs/{job_id}/stop")
async def stop_print(request: Request, job_id: str) -> object:
    job = await request.app.state.ctx.printing.stop_job(job_id)
    return succeed({"job": present(job)})


@router.post("/jobs/{job_id}/continue")
async def continue_print(request: Request, job_id: str) -> object:
    job = await request.app.state.ctx.printing.continue_job(job_id)
    return succeed({"job": present(job)})


@router.post("/jobs/{job_id}/reprint-last")
async def reprint_last(request: Request, job_id: str) -> object:
    job = await request.app.state.ctx.printing.reprint_last_page(job_id)
    return succeed({"job": present(job)})


@router.post("/jobs/{job_id}/discard")
async def discard_print(request: Request, job_id: str) -> object:
    job = await request.app.state.ctx.printing.discard_run(job_id)
    return succeed({"job": present(job)})


@router.post("/jobs/{job_id}/retry")
def retry(request: Request, job_id: str) -> object:
    job = request.app.state.ctx.converter.retry(job_id)
    return succeed({"job": present(job)})


@router.post("/jobs/{job_id}/trash")
async def trash_job(request: Request, job_id: str) -> object:
    message, job = await request.app.state.ctx.trash.move(job_id)
    return succeed({"message": message, "job": present(job)})


@router.post("/jobs/{job_id}/restore")
async def restore_job(request: Request, job_id: str) -> object:
    job = await request.app.state.ctx.trash.restore(job_id)
    return succeed({"message": restored(), "job": present(job)})


@router.delete("/jobs/{job_id}")
async def remove(request: Request, job_id: str) -> object:
    message = await request.app.state.ctx.trash.forget(job_id)
    return succeed({"message": message})


@router.get("/events")
def events(request: Request) -> StreamingResponse:
    stream = request.app.state.ctx.events.stream()
    return StreamingResponse(stream, media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


def _job(request: Request, job_id: str) -> Job:
    job = request.app.state.ctx.jobs.get(job_id)
    if job is None:
        raise UserError(not_found(), 404)
    return job


def _download_name(original: str) -> str:
    stem = Path(original).stem
    cleaned = "".join(ch for ch in stem if ch.isalnum() or ch in " ._-").strip()[:80]
    return f"{cleaned or 'document'}.pdf"
