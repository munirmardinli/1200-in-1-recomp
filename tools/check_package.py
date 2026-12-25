#!/usr/bin/env python3
"""Verify a packaged release archive and its SHA-256 sidecar.

  python3 tools/check_package.py dist/In1200Recomp-v0.1.0-linux-x86_64.AppImage
"""
from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path

FORBIDDEN_SUFFIXES = {".nes", ".fds", ".unf", ".unif", ".sav"}


def fail(message: str) -> None:
    raise SystemExit(message)


def extract_appimage(archive: Path, tmp: str) -> None:
    archive.chmod(archive.stat().st_mode | 0o111)
    env = os.environ.copy()
    env["APPIMAGE_EXTRACT_AND_RUN"] = "1"
    subprocess.run(
        [str(archive.resolve()), "--appimage-extract"],
        cwd=tmp,
        env=env,
        check=True,
        stdout=subprocess.DEVNULL,
    )


def appimage_members(archive: Path) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        extract_appimage(archive, tmp)
        root = Path(tmp) / "squashfs-root"
        if not root.is_dir():
            fail(f"AppImage did not extract: {archive}")
        return [path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()]


def dmg_members(archive: Path) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        mount = Path(tmp) / "mnt"
        mount.mkdir()
        attach = [
            "hdiutil", "attach", str(archive.resolve()),
            "-nobrowse", "-readonly", "-mountpoint", str(mount),
        ]
        last_error = ""
        for attempt in range(6):
            result = subprocess.run(attach, capture_output=True, text=True)
            if result.returncode == 0:
                last_error = ""
                break
            last_error = (result.stderr or result.stdout or "").strip()
            busy = "Resource busy" in last_error or "Resource temporarily unavailable" in last_error
            if not busy or attempt == 5:
                fail(last_error or f"could not attach {archive.name}")
            time.sleep(2 * (attempt + 1))
        if last_error:
            fail(last_error)
        try:
            return [path.relative_to(mount).as_posix() for path in mount.rglob("*") if path.is_file()]
        finally:
            subprocess.run(["hdiutil", "detach", str(mount), "-quiet"], check=False)


def members(archive: Path) -> list[str]:
    if archive.name.endswith(".AppImage"):
        return appimage_members(archive)
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as zf:
            return zf.namelist()
    if archive.suffix == ".dmg":
        return dmg_members(archive)
    if archive.name.endswith(".tar.xz"):
        with tarfile.open(archive, "r:xz") as tf:
            return tf.getnames()
    fail(f"unsupported archive: {archive}")
    return []


def check_names(names: list[str]) -> None:
    lowered = [name.replace("\\", "/") for name in names]
    if not any(name.endswith("recomplauncher.json") for name in lowered):
        fail("archive is missing recomplauncher.json")
    if not any(name.endswith("In1200Recomp") or name.endswith("In1200Recomp.app/Contents/MacOS/In1200Recomp") for name in lowered):
        fail("archive is missing the launcher program")
    for name in lowered:
        suffix = Path(name).suffix.lower()
        if suffix in FORBIDDEN_SUFFIXES:
            fail(f"archive contains a ROM or save: {name}")
        path = Path(name)
        if "generated" in path.parts and path.suffix == ".c":
            fail(f"archive contains generated game C: {name}")


def check_sidecar(archive: Path) -> None:
    sidecar = archive.with_name(archive.name + ".sha256")
    if not sidecar.is_file():
        fail(f"missing checksum: {sidecar}")
    expected = sidecar.read_text(encoding="utf-8").split()[0]
    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
    if expected != actual:
        fail(f"checksum mismatch for {archive.name}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archives", nargs="+", type=Path)
    args = parser.parse_args()
    for archive in args.archives:
        if not archive.is_file():
            fail(f"missing archive: {archive}")
        check_sidecar(archive)
        check_names(members(archive))
        print(f"package checks passed: {archive.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
