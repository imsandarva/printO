"""Turn a paste tally into the one sentence the counter should show."""

from printo.messages import (
    audio_unsupported,
    bad_type,
    counter_full,
    counter_full_after,
    folders_unsupported,
    import_failed,
    import_mixed,
    import_none,
    imported_files,
    video_unsupported,
)

_CAP = 500


def describe(tried: int, imported: int, video: int = 0, audio: int = 0, other: int = 0, folders: int = 0, problems: list[str] | None = None, full: bool = False) -> dict | None:
    tried, imported, video, audio, other, folders = (_fit(n) for n in (tried, imported, video, audio, other, folders))
    issues = _issues(problems)
    if tried < imported:
        tried = imported
    skips = video + audio + other + folders
    if tried <= 0 and imported <= 0 and not issues and not full:
        return None
    if full:
        return _dialog("full", "Too full", counter_full() if imported <= 0 else counter_full_after(imported))
    if imported > 0 and not skips and not issues:
        return {"form": "snack", "tone": "plain", "title": "", "message": imported_files(imported)}
    if imported <= 0 and not issues and video and not (audio or other or folders):
        return _dialog("video", "", video_unsupported(video))
    if imported <= 0 and not issues and audio and not (video or other or folders):
        return _dialog("audio", "", audio_unsupported(audio))
    if imported <= 0 and not issues and folders and not (video or audio or other):
        return _dialog("warn", "", folders_unsupported())
    if imported <= 0 and not issues and other == 1 and tried == 1 and not (video or audio or folders):
        return _dialog("warn", "", bad_type())
    if imported > 0 and skips and not issues:
        return _dialog("warn", "Some files weren't added", import_mixed(max(tried, imported + skips), imported))
    if imported <= 0 and skips and not issues:
        return _dialog("warn", "", import_none(max(tried, skips)))
    if imported <= 0 and len(issues) == 1 and not skips:
        return _dialog("warn", "", issues[0])
    title = "Couldn't add those files" if imported <= 0 else "Some files weren't added"
    return _dialog("warn", title, import_failed(max(tried, imported + skips + len(issues)), imported))


def _dialog(tone: str, title: str, message: str) -> dict:
    return {"form": "dialog", "tone": tone, "title": title, "message": message}


def _fit(value: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        return 0
    return value if value < _CAP else _CAP


def _issues(problems: list[str] | None) -> list[str]:
    if not problems:
        return []
    kept: list[str] = []
    for item in list(problems)[:6]:
        if not isinstance(item, str):
            continue
        text = " ".join(item.split())[:180]
        if text:
            kept.append(text)
    return kept
