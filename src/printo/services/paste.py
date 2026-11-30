"""Take files from this computer and put them through the same door a phone uses."""

import asyncio
import logging
import stat
from collections.abc import AsyncIterator
from pathlib import Path

from printo.config import Settings
from printo.domain.job import Job
from printo.errors import UserError
from printo.messages import audio_unsupported, bad_type, counter_full, empty_file, not_found, too_big, unreadable, video_unsupported
from printo.services.clipboard import desktop_paths
from printo.services.ingest import Ingest
from printo.services.media import refusal
from printo.services.notice import describe

log = logging.getLogger("printo.paste")

_CAP = 200
_CHUNK = 1024 * 1024


class _Tally:
    def __init__(self, tried: int) -> None:
        self.tried = tried
        self.imported = 0
        self.video = 0
        self.audio = 0
        self.other = 0
        self.folders = 0
        self.problems: list[str] = []
        self.full = False


class Paste:
    def __init__(self, ingest: Ingest, settings: Settings, read_paths=None) -> None:
        self.ingest = ingest
        self.settings = settings
        self.read_paths = read_paths or desktop_paths

    async def receive(self, filename: str, blocks: AsyncIterator[bytes]) -> Job:
        iterator = blocks.__aiter__()
        try:
            first = await anext(iterator)
        except StopAsyncIteration:
            first = b""
        reason = refusal(filename, first[:64])
        if reason:
            raise UserError(_short(reason), 415, reason=reason)
        try:
            return await self.ingest.accept(filename or "file", _replay(first, iterator), "counter", metered=False)
        except UserError as exc:
            raise _marked(exc) from None

    async def from_clipboard(self) -> dict | None:
        paths = await asyncio.to_thread(self.read_paths)
        if not paths:
            return None
        return await self.import_paths(list(paths)[:_CAP])

    async def import_paths(self, paths: list[Path]) -> dict | None:
        tally = _Tally(len(paths))
        for path in paths:
            if tally.full:
                break
            await self._one(path, tally)
        if tally.imported:
            log.info("pasted %s file(s) from this computer", tally.imported)
        return describe(tally.tried, tally.imported, tally.video, tally.audio, tally.other, tally.folders, tally.problems, tally.full)

    async def _one(self, path: Path, tally: _Tally) -> None:
        if not _keep(path, self.settings.max_upload_bytes, tally):
            return
        try:
            await self.ingest.accept(path.name, _file_blocks(path), "counter", metered=False)
        except UserError as exc:
            _count(exc, tally)
            return
        tally.imported += 1


def _keep(path: Path, limit: int, tally: _Tally) -> bool:
    try:
        info = path.stat()
    except FileNotFoundError:
        tally.problems.append(not_found())
        return False
    except OSError:
        tally.problems.append(unreadable())
        return False
    if stat.S_ISDIR(info.st_mode):
        tally.folders += 1
        return False
    if not stat.S_ISREG(info.st_mode):
        tally.other += 1
        return False
    if info.st_size > limit:
        tally.problems.append(too_big())
        return False
    if info.st_size == 0:
        tally.problems.append(empty_file())
        return False
    try:
        with path.open("rb") as handle:
            head = handle.read(64)
    except OSError:
        tally.problems.append(unreadable())
        return False
    reason = refusal(path.name, head)
    if reason == "video":
        tally.video += 1
        return False
    if reason == "audio":
        tally.audio += 1
        return False
    return True


def _count(exc: UserError, tally: _Tally) -> None:
    marked = _marked(exc)
    if marked.reason == "full":
        tally.full = True
        return
    if marked.reason == "video":
        tally.video += 1
        return
    if marked.reason == "audio":
        tally.audio += 1
        return
    if marked.reason == "unsupported":
        tally.other += 1
        return
    tally.problems.append(marked.message)


def _marked(exc: UserError) -> UserError:
    if exc.reason:
        return exc
    if exc.status == 507:
        return UserError(counter_full(), 507, reason="full")
    if exc.message == bad_type():
        return UserError(exc.message, 415, reason="unsupported")
    return exc


def _short(reason: str) -> str:
    if reason == "video":
        return video_unsupported(1)
    if reason == "audio":
        return audio_unsupported(1)
    return bad_type()


async def _replay(first: bytes, iterator: AsyncIterator[bytes]) -> AsyncIterator[bytes]:
    if first:
        yield first
    async for block in iterator:
        if block:
            yield block


async def _file_blocks(path: Path) -> AsyncIterator[bytes]:
    with path.open("rb") as handle:
        while block := handle.read(_CHUNK):
            yield block
