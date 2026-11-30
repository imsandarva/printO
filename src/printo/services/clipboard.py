"""Files the shopkeeper copied in the file manager.

The page is given those files when the browser can read them. When it cannot, the desktop
clipboard still holds their addresses, and this process can read that list because it runs
on the same computer. A cut is taken as a copy: the originals are left where they are.
"""

import json
import logging
import os
import shutil
import subprocess
import urllib.parse
from pathlib import Path

log = logging.getLogger("printo.clipboard")

_GNOME = "x-special/gnome-copied-files"
_URIS = "text/uri-list"
_ACTIONS = {"copy", "cut"}
_GTK = r"""
import json
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk
Gtk.init([])
clip = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)

def grab(name):
    data = clip.wait_for_contents(Gdk.Atom.intern(name, False))
    if data is None:
        return ""
    raw = data.get_data()
    return raw.decode("utf-8", "replace") if raw else ""

print(json.dumps({"gnome": grab("x-special/gnome-copied-files"), "uris": grab("text/uri-list")}))
"""


def desktop_paths() -> list[Path]:
    try:
        gnome, uris = _read()
    except Exception:
        log.warning("couldn't read copied files", exc_info=True)
        return []
    return paths_from(gnome, uris)


def paths_from(gnome: str, uris: str) -> list[Path]:
    lines = _body(gnome) or _body(uris)
    found: list[Path] = []
    seen: set[str] = set()
    for line in lines:
        path = _file_uri(line)
        if path is None:
            continue
        key = os.path.normpath(str(path))
        if key in seen:
            continue
        seen.add(key)
        found.append(Path(key))
    return found


def _body(text: str) -> list[str]:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip() and not line.strip().startswith("#")]
    if lines and lines[0] in _ACTIONS:
        return lines[1:]
    return lines


def _file_uri(line: str) -> Path | None:
    if not line.lower().startswith("file:"):
        return None
    parsed = urllib.parse.urlparse(line)
    if parsed.scheme != "file" or parsed.netloc not in ("", "localhost"):
        return None
    raw = urllib.parse.unquote(parsed.path)
    if not raw.startswith("/"):
        return None
    return Path(raw)


def _read() -> tuple[str, str]:
    # Wayland file copies are not on the X clipboard, so xclip would miss them there.
    if os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-paste"):
        return _run(["wl-paste", "-n", "-t", _GNOME]), _run(["wl-paste", "-n", "-t", _URIS])
    if os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY") and shutil.which("xclip"):
        return _run(["xclip", "-selection", "clipboard", "-t", _GNOME, "-o"]), _run(["xclip", "-selection", "clipboard", "-t", _URIS, "-o"])
    return _gtk()


def _run(argv: list[str]) -> str:
    try:
        done = subprocess.run(argv, capture_output=True, timeout=1.5, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if done.returncode != 0 or not done.stdout:
        return ""
    return done.stdout.decode("utf-8", "replace")


def _gtk() -> tuple[str, str]:
    python = "/usr/bin/python3" if Path("/usr/bin/python3").is_file() else "python3"
    try:
        done = subprocess.run([python, "-c", _GTK], capture_output=True, timeout=2.5, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return "", ""
    if done.returncode != 0 or not done.stdout:
        return "", ""
    try:
        body = json.loads(done.stdout.decode("utf-8", "replace"))
    except json.JSONDecodeError:
        return "", ""
    if not isinstance(body, dict):
        return "", ""
    return str(body.get("gnome") or ""), str(body.get("uris") or "")
