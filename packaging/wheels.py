"""Download the shop computer's libraries from the lock file.

Ubuntu 26 runs Python 3.14. The lock already names the versions this program was
built with, so the package takes those wheels and checks each file against the
recorded digest. Dev-only libraries are left out.
"""

import hashlib
import sys
import tomllib
import urllib.request
from pathlib import Path

from packaging.markers import Marker

_ENV = {
    "python_version": "3.14",
    "python_full_version": "3.14.4",
    "sys_platform": "linux",
    "platform_system": "Linux",
    "platform_machine": "x86_64",
    "os_name": "posix",
    "implementation_name": "cpython",
    "extra": "",
}
_SKIP = ("musllinux", "aarch64", "i686", "armv7", "win32", "win_amd", "macosx", "ios_", "pp3", "riscv", "ppc64", "s390", "cp314t")


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    dest = Path(sys.argv[1])
    dest.mkdir(parents=True, exist_ok=True)
    lock = tomllib.loads((root / "uv.lock").read_text(encoding="utf-8"))
    packages = {item["name"]: item for item in lock["package"]}
    for name in sorted(closure(packages)):
        wheel = pick(packages[name])
        if wheel is None:
            raise SystemExit(f"{name} has no library build for the shop computer.")
        save(dest, wheel)


def closure(packages: dict) -> set[str]:
    seen: set[str] = set()
    waiting = [item["name"] for item in packages["printo"].get("dependencies", []) if keep(item)]
    while waiting:
        name = waiting.pop()
        if name in seen or name == "printo":
            continue
        seen.add(name)
        waiting.extend(item["name"] for item in packages[name].get("dependencies", []) if keep(item))
    return seen


def keep(dep: dict) -> bool:
    marker = dep.get("marker")
    return True if not marker else Marker(marker).evaluate(_ENV)


def pick(package: dict) -> dict | None:
    best: dict | None = None
    score = -1
    for wheel in package.get("wheels", []):
        rank = _rank(wheel["url"].rsplit("/", 1)[-1])
        if rank > score:
            best, score = wheel, rank
    return best


def _rank(name: str) -> int:
    if "py3-none-any" in name or "py2.py3-none-any" in name:
        return 10
    if "manylinux" not in name or "x86_64" not in name or any(part in name for part in _SKIP):
        return -1
    if "cp314-cp314-" in name:
        return 100
    if "abi3" in name:
        return 80
    return -1


def save(dest: Path, wheel: dict) -> None:
    name = wheel["url"].rsplit("/", 1)[-1]
    path = dest / name
    digest = hashlib.sha256()
    request = urllib.request.Request(wheel["url"], headers={"User-Agent": "printo-package"})
    with urllib.request.urlopen(request, timeout=180) as response, path.open("wb") as handle:
        while chunk := response.read(1024 * 256):
            handle.write(chunk)
            digest.update(chunk)
    recorded = wheel["hash"].removeprefix("sha256:")
    if digest.hexdigest() != recorded:
        path.unlink(missing_ok=True)
        raise SystemExit(f"{name} didn't match its recorded check, so it was not kept.")


if __name__ == "__main__":
    main()
