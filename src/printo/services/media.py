"""Spot a video or a sound file before it is copied in. Photos and documents are left for the normal check."""

from pathlib import Path

# The same brands sniff.py treats as photos. A phone picture must not be called a video.
_HEIF = {b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"heif", b"mif1", b"msf1"}
_VIDEO_BRANDS = {b"isom", b"iso2", b"mp41", b"mp42", b"avc1", b"M4V ", b"M4VH", b"qt  ", b"MSNV", b"3gp4", b"3gp5", b"3gp6", b"3g2a", b"mmp4", b"dash"}
_AUDIO_BRANDS = {b"M4A ", b"M4B "}
_VIDEO_EXT = {".mp4", ".m4v", ".mov", ".mkv", ".webm", ".avi", ".mpeg", ".mpg", ".wmv", ".flv", ".3gp", ".3g2", ".ts", ".mts", ".m2ts", ".ogv", ".vob"}
_AUDIO_EXT = {".mp3", ".wav", ".flac", ".aac", ".ogg", ".oga", ".m4a", ".wma", ".aiff", ".aif", ".opus", ".amr", ".mid", ".midi", ".m4b"}


def refusal(name: str, head: bytes) -> str | None:
    """``video`` or ``audio`` when the file cannot be printed. ``None`` when it might still be fine."""
    if _printable(head):
        return None
    found = _magic(name, head)
    if found:
        return found
    ext = Path(name).suffix.lower()
    if ext in _VIDEO_EXT:
        return "video"
    if ext in _AUDIO_EXT:
        return "audio"
    return None


def _printable(head: bytes) -> bool:
    if head.startswith(b"%PDF") or head.startswith(b"\xff\xd8\xff") or head.startswith(b"\x89PNG\r\n\x1a\n"):
        return True
    if head.startswith(b"GIF87a") or head.startswith(b"GIF89a") or head.startswith(b"BM"):
        return True
    if head.startswith(b"II*\x00") or head.startswith(b"MM\x00*") or head.startswith(b"{\\rtf") or head.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return True
    if head.startswith(b"PK\x03\x04"):
        return True
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return True
    brand = _brand(head)
    return brand in _HEIF if brand else False


def _magic(name: str, head: bytes) -> str | None:
    brand = _brand(head)
    if brand in _VIDEO_BRANDS:
        return "video"
    if brand in _AUDIO_BRANDS:
        return "audio"
    if head.startswith(b"\x1a\x45\xdf\xa3"):
        return "video"
    if head.startswith(b"ID3") or head.startswith(b"fLaC"):
        return "audio"
    if head.startswith(b"OggS"):
        return "video" if Path(name).suffix.lower() == ".ogv" else "audio"
    if len(head) >= 12 and head[:4] == b"RIFF":
        mark = head[8:12]
        if mark == b"WAVE":
            return "audio"
        if mark == b"AVI ":
            return "video"
    return None


def _brand(head: bytes) -> bytes | None:
    if len(head) >= 12 and head[4:8] == b"ftyp":
        return head[8:12]
    return None
