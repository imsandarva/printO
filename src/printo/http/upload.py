"""Read an upload in pieces, so a large file is never held all at once."""

from fastapi import UploadFile


async def blocks(file: UploadFile):
    while True:
        block = await file.read(1024 * 1024)
        if not block:
            break
        yield block
