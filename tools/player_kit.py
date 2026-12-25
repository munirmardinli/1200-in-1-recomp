#!/usr/bin/env python3
"""Pack the Linux or macOS player kit. GitHub builds this without a ROM.

The kit contains the sources needed to build the game. The player's own
.nes stays on their computer.

  python3 tools/player_kit.py package
  python3 tools/player_kit.py smoke dist/In1200Recomp-v0.1.0-linux-x86_64.AppImage
"""
from __future__ import annotations

import argparse
import hashlib
import os
import platform
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE = "In1200Recomp"
PACKAGE = "In1200Recomp"
COPY_NAMES = (
    "CMakeLists.txt",
    "VERSION",
    "README.md",
    "CHANGELOG.md",
    "recomplauncher.json",
    "title.toml",
    "game.toml",
    "src",
    "assets",
    "seeds",
    "mods",
    "docs",
    "packaging",
    "patches",
    "tools",
    "nesrecomp",
    "recomp-ui",
)
SKIP_DIR_NAMES = {".git", "build", "dist", "game", "__pycache__", ".cache"}


def version() -> str:
    return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def fail(message: str) -> None:
    raise SystemExit(message)


def ignore_copy(directory: str, names: list[str]) -> set[str]:
    skipped = set()
    for name in names:
        path = Path(directory) / name
        if name in SKIP_DIR_NAMES or name == "CMakeFiles" or name.endswith(".pyc"):
            skipped.add(name)
        elif path.is_dir() and name.startswith("build"):
            skipped.add(name)
        if name.endswith(".nes") or name.endswith(".NES"):
            skipped.add(name)
    return skipped


def copy_item(src: Path, dst: Path) -> None:
    if src.is_dir():
        shutil.copytree(src, dst, ignore=ignore_copy, symlinks=True, dirs_exist_ok=True)
    else:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def host_kind() -> str:
    system = platform.system()
    machine = platform.machine().lower()
    if system == "Linux" and machine in {"x86_64", "amd64"}:
        return "linux"
    if system == "Darwin":
        return "macos"
    fail("package the player kit on Linux x86-64 or on macOS")
    return ""


def macos_arch() -> str:
    machine = platform.machine().lower()
    if machine in {"arm64", "aarch64"}:
        return "arm64"
    if machine in {"x86_64", "amd64"}:
        return "x86_64"
    fail(f"unsupported macOS architecture: {machine}")
    return machine


def run_hdiutil(argv: list[str], attempts: int = 6) -> None:
    """Run hdiutil, retrying the macOS 'Resource busy' flake."""
    last: subprocess.CompletedProcess[str] | None = None
    for attempt in range(attempts):
        last = subprocess.run(argv, capture_output=True, text=True)
        if last.returncode == 0:
            if last.stdout:
                print(last.stdout, end="")
            if last.stderr:
                print(last.stderr, end="", file=sys.stderr)
            return
        detail = (last.stderr or last.stdout or "").strip()
        busy = "Resource busy" in detail or "Resource temporarily unavailable" in detail
        if not busy or attempt == attempts - 1:
            if detail:
                print(detail, file=sys.stderr)
            raise subprocess.CalledProcessError(last.returncode, argv, last.stdout, last.stderr)
        dest = Path(argv[-1])
        if dest.suffix == ".dmg" and dest.exists():
            dest.unlink()
        time.sleep(2 * (attempt + 1))
    if last is not None:
        raise subprocess.CalledProcessError(last.returncode, argv, last.stdout, last.stderr)


def write_sha256(archive: Path) -> Path:
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    sidecar = archive.with_name(archive.name + ".sha256")
    sidecar.write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    return sidecar


def reject_roms(root: Path) -> None:
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        name = path.name
        if path.suffix.lower() in {".nes", ".fds", ".unf"}:
            fail(f"kit contains a ROM: {path}")
        if "generated" in path.parts and name.endswith(".c"):
            fail(f"kit contains generated game C: {path}")


def stage_kit_tree(kit: Path) -> None:
    kit.mkdir(parents=True, exist_ok=True)
    for name in COPY_NAMES:
        src = ROOT / name
        if src.exists():
            copy_item(src, kit / name)
    start = ROOT / "packaging" / "release" / "START_HERE.txt"
    text = start.read_text(encoding="utf-8").replace("@VERSION@", version())
    (kit / "START_HERE.txt").write_text(text, encoding="utf-8")
    reject_roms(kit)


def write_info_plist(app: Path) -> None:
    plist = app / "Contents" / "Info.plist"
    plist.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDevelopmentRegion</key>
  <string>en</string>
  <key>CFBundleDisplayName</key>
  <string>1200-in-1</string>
  <key>CFBundleExecutable</key>
  <string>In1200Recomp</string>
  <key>CFBundleIdentifier</key>
  <string>com.munirmardinli.in1200recomp</string>
  <key>CFBundleInfoDictionaryVersion</key>
  <string>6.0</string>
  <key>CFBundleName</key>
  <string>In1200Recomp</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>VERSION_PLACEHOLDER</string>
  <key>CFBundleVersion</key>
  <string>VERSION_PLACEHOLDER</string>
  <key>NSHighResolutionCapable</key>
  <true/>
</dict>
</plist>
""".replace("VERSION_PLACEHOLDER", version()),
        encoding="utf-8",
    )


def stage_linux(stage: Path) -> None:
    if stage.exists():
        shutil.rmtree(stage)
    kit = stage / "usr" / "kit"
    stage_kit_tree(kit)
    launcher = stage / "usr" / "bin" / EXE
    launcher.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "packaging" / "linux" / EXE, launcher)
    launcher.chmod(0o755)
    shutil.copy2(ROOT / "recomplauncher.json", stage / "recomplauncher.json")
    shutil.copy2(ROOT / "packaging" / "linux" / "AppRun", stage / "AppRun")
    (stage / "AppRun").chmod(0o755)
    shutil.copy2(ROOT / "packaging" / "linux" / "In1200Recomp.desktop", stage / "In1200Recomp.desktop")
    shutil.copy2(ROOT / "assets" / "nesrecomp.png", stage / "In1200Recomp.png")


def stage_macos_app(stage: Path) -> Path:
    if stage.exists():
        shutil.rmtree(stage)
    app = stage / f"{EXE}.app"
    macos_dir = app / "Contents" / "MacOS"
    resources = app / "Contents" / "Resources"
    macos_dir.mkdir(parents=True)
    resources.mkdir(parents=True)
    kit = resources / "kit"
    stage_kit_tree(kit)
    launcher = macos_dir / EXE
    shutil.copy2(ROOT / "packaging" / "macos" / EXE, launcher)
    launcher.chmod(0o755)
    write_info_plist(app)
    shutil.copy2(ROOT / "assets" / "nesrecomp.png", resources / "In1200Recomp.png")
    shutil.copy2(ROOT / "recomplauncher.json", stage / "recomplauncher.json")
    return app


def package_linux() -> None:
    appimagetool = shutil.which("appimagetool")
    if not appimagetool:
        fail("appimagetool not found")
    out = ROOT / "dist"
    out.mkdir(parents=True, exist_ok=True)
    ver = version()
    with tempfile.TemporaryDirectory(prefix="in1200-kit-") as tmp:
        stage = Path(tmp) / f"{EXE}.AppDir"
        stage_linux(stage)
        folder = out / f"{PACKAGE}-v{ver}-linux"
        if folder.exists():
            shutil.rmtree(folder)
        shutil.copytree(stage, folder, symlinks=True)
        tarball = out / f"{PACKAGE}-v{ver}-linux-x86_64.tar.xz"
        if tarball.exists():
            tarball.unlink()
        with tarfile.open(tarball, "w:xz") as tar:
            tar.add(folder, arcname=folder.name)
        write_sha256(tarball)
        image = out / f"{PACKAGE}-v{ver}-linux-x86_64.AppImage"
        if image.exists():
            image.unlink()
        env = os.environ.copy()
        env["ARCH"] = "x86_64"
        subprocess.check_call([appimagetool, str(stage), str(image)], env=env)
        image.chmod(image.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        write_sha256(image)
        print(image)
        print(image.with_name(image.name + ".sha256"))


def package_macos() -> None:
    out = ROOT / "dist"
    out.mkdir(parents=True, exist_ok=True)
    ver = version()
    arch = macos_arch()
    with tempfile.TemporaryDirectory(prefix="in1200-mac-") as tmp:
        stage = Path(tmp) / f"{PACKAGE}-v{ver}-macos-{arch}"
        app = stage_macos_app(stage)
        subprocess.check_call(["codesign", "-s", "-", "--force", "--deep", str(app)])
        archive = out / f"{PACKAGE}-v{ver}-macos-{arch}.zip"
        if archive.exists():
            archive.unlink()
        subprocess.check_call(["ditto", "-c", "-k", "--keepParent", str(stage), str(archive)])
        write_sha256(archive)
        image = out / f"{PACKAGE}-v{ver}-macos-{arch}.dmg"
        if image.exists():
            image.unlink()
        run_hdiutil([
            "hdiutil", "create",
            "-volname", "1200-in-1",
            "-srcfolder", str(stage),
            "-ov",
            "-format", "UDZO",
            str(image),
        ])
        write_sha256(image)
        print(archive)
        print(archive.with_name(archive.name + ".sha256"))
        print(image)
        print(image.with_name(image.name + ".sha256"))


def package() -> None:
    if not (ROOT / "assets" / "nesrecomp.png").is_file():
        subprocess.check_call([os.environ.get("PYTHON", "python3"), str(ROOT / "tools" / "make_icon.py")])
    if host_kind() == "linux":
        package_linux()
        return
    package_macos()


def smoke(archive: Path) -> None:
    if not archive.is_file():
        fail(f"missing package: {archive}")
    with tempfile.TemporaryDirectory(prefix="in1200-smoke-") as tmp:
        root = Path(tmp)
        if archive.name.endswith(".AppImage"):
            archive.chmod(archive.stat().st_mode | 0o111)
            subprocess.check_call(
                [str(archive.resolve()), "--appimage-extract"],
                cwd=root,
                env={**os.environ, "APPIMAGE_EXTRACT_AND_RUN": "1"},
                stdout=subprocess.DEVNULL,
            )
            tree = root / "squashfs-root"
            launcher = tree / "usr" / "bin" / EXE
            kit = tree / "usr" / "kit"
        elif archive.suffix == ".zip":
            subprocess.check_call(["ditto", "-x", "-k", str(archive), str(root)])
            nested = root / f"{PACKAGE}-v{version()}-macos-{macos_arch()}"
            tree = nested if nested.is_dir() else root
            launcher = tree / f"{EXE}.app" / "Contents" / "MacOS" / EXE
            kit = tree / f"{EXE}.app" / "Contents" / "Resources" / "kit"
        else:
            fail(f"unsupported package: {archive}")
        if not launcher.is_file() or not (kit / "recomplauncher.json").is_file():
            fail("package is missing the player kit")
        reject_roms(kit)
        print(f"smoke ok: {archive.name}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("package", "smoke"))
    parser.add_argument("archive", nargs="?")
    args = parser.parse_args()
    if args.command == "package":
        package()
        return 0
    if not args.archive:
        fail("smoke needs a package path")
    smoke(Path(args.archive))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
