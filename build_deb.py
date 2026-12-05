#!/usr/bin/env python3
"""Build the shop package, name it with the version, and optionally copy it to sisterpc."""

import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "pyproject.toml"
BUILD = ROOT / "packaging" / "build"
DIST = ROOT / "dist"


def version() -> str:
    with PROJECT.open("rb") as handle:
        found = str(tomllib.load(handle)["project"]["version"]).strip()
    if not found:
        raise SystemExit("The version in pyproject.toml is empty.")
    return found


def build() -> Path:
    if not BUILD.is_file():
        raise SystemExit("The package build script is missing.")
    made = subprocess.run([str(BUILD)], cwd=ROOT, text=True, capture_output=True)
    if made.returncode != 0:
        sys.stderr.write(made.stderr or made.stdout)
        raise SystemExit(made.returncode)
    built = Path(made.stdout.strip().splitlines()[-1])
    if not built.is_file():
        raise SystemExit("The package build did not leave a .deb file.")
    named = DIST / f"printo_{version()}.deb"
    DIST.mkdir(parents=True, exist_ok=True)
    shutil.copy2(built, named)
    return named


def wants_send() -> bool:
    answer = input("do you want to send this to sisterpc over ssh? [y/n] ").strip().lower()
    return answer in {"y", "yes"}


def send(package: Path) -> None:
    subprocess.run(["scp", str(package), f"sisterpc:~/{package.name}"], check=True)


def main() -> None:
    package = build()
    print(package)
    if wants_send():
        send(package)
        print(f"Sent to sisterpc:~/{package.name}")


if __name__ == "__main__":
    main()
