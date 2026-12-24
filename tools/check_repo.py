#!/usr/bin/env python3
"""Checks that can run without the game ROM."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?$")
FORBIDDEN_SUFFIXES = {".nes", ".fds", ".unf", ".unif", ".sav"}
REQUIRED = (
    "VERSION",
    "README.md",
    "CHANGELOG.md",
    "recomplauncher.json",
    "title.toml",
    "game.toml",
    "assets/nesrecomp.png",
    "assets/nesrecomp.ico",
    "tools/player_kit.py",
    "tools/verify_rom.py",
    "tools/prepare.py",
    "tools/host_env.py",
    "tools/title_defaults.py",
    "src/host_extras.c",
    "packaging/player/launch.py",
    "packaging/linux/In1200Recomp",
    "packaging/macos/In1200Recomp",
    "patches/mapper-227.patch",
    "docs/README.md",
    ".github/workflows/linux.yml",
    ".github/workflows/macos.yml",
    ".github/workflows/release.yml",
    "nesrecomp/recompiler/CMakeLists.txt",
    "recomp-ui/recomp_ui.cmake",
)


def fail(message: str) -> None:
    raise SystemExit(message)


def tracked_files() -> list[str]:
    out = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return [item.decode("utf-8") for item in out.split(b"\0") if item]


def check_tracked(paths: list[str]) -> None:
    for relative in paths:
        path = Path(relative)
        suffix = path.suffix.lower()
        if relative.startswith((
            "game/",
            "build/",
            "dist/",
            "saves/",
            "recompdata/",
        )) and path.name != ".gitkeep":
            fail(f"tracked player or build path: {relative}")
        if suffix in FORBIDDEN_SUFFIXES:
            fail(f"tracked dump: {relative}")
        if path.name.endswith("_dispatch.c") or (
            "generated" in path.parts and path.suffix == ".c"
        ):
            fail(f"tracked generated game C: {relative}")


def check_version(tag: str | None) -> str:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    if not VERSION_RE.fullmatch(version):
        fail(f"VERSION is not a release version: {version}")
    if tag:
        expected = f"v{version}"
        if tag != expected:
            fail(f"tag {tag} does not match VERSION {version}; expected {expected}")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    if f"## {version}" not in changelog:
        fail(f"CHANGELOG.md has no section for {version}")
    return version


def check_manifest() -> None:
    manifest = json.loads((ROOT / "recomplauncher.json").read_text(encoding="utf-8"))
    if manifest.get("format") != 1:
        fail("recomplauncher.json format must be 1")
    programs = manifest.get("start", {}).get("program", [])
    for needed in (
        "In1200Recomp.app",
        "In1200Recomp-linux-x86_64.AppImage",
        "In1200Recomp",
    ):
        if needed not in programs:
            fail(f"recomplauncher.json start.program is missing {needed}")
    if os.environ.get("CHECK_SCHEMA") != "1":
        return
    try:
        import jsonschema
    except ImportError as exc:
        fail("CHECK_SCHEMA=1 needs the jsonschema package")
    schema_url = manifest["$schema"]
    with urllib.request.urlopen(schema_url, timeout=30) as response:
        schema = json.loads(response.read().decode("utf-8"))
    jsonschema.validate(manifest, schema)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", default="")
    args = parser.parse_args()
    for relative in REQUIRED:
        if not (ROOT / relative).is_file():
            fail(f"missing {relative}")
    check_tracked(tracked_files())
    version = check_version(args.tag or None)
    check_manifest()
    print(f"repository checks passed for {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
