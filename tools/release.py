#!/usr/bin/env python3
"""Build and package a player kit for this machine. No ROM is read."""
from __future__ import annotations

import argparse
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(argv: list[str]) -> None:
    print("+ " + " ".join(argv), flush=True)
    subprocess.run(argv, cwd=ROOT, check=True)


def version() -> str:
    return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def host_package_names() -> list[str]:
    ver = version()
    if platform.system() == "Darwin":
        machine = platform.machine().lower()
        arch = "arm64" if machine in {"arm64", "aarch64"} else "x86_64"
        return [
            f"In1200Recomp-v{ver}-macos-{arch}.dmg",
            f"In1200Recomp-v{ver}-macos-{arch}.zip",
        ]
    return [
        f"In1200Recomp-v{ver}-linux-x86_64.AppImage",
        f"In1200Recomp-v{ver}-linux-x86_64.tar.xz",
    ]


def release_packages() -> list[Path]:
    dist = ROOT / "dist"
    found = [dist / name for name in host_package_names() if (dist / name).is_file()]
    if not found:
        raise SystemExit("missing release package")
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-build", action="store_true")
    args = parser.parse_args()
    tag = os.environ.get("GITHUB_REF_NAME", "") if os.environ.get("GITHUB_REF_TYPE") == "tag" else ""
    check = [sys.executable, "tools/check_repo.py"]
    if tag:
        check += ["--tag", tag]
    run(check)
    if not args.skip_build:
        run([sys.executable, "tools/make_icon.py"])
        run([sys.executable, "tools/player_kit.py", "package"])
    built = release_packages()
    smoke_targets = [
        path for path in built
        if path.name.endswith((".AppImage", ".zip"))
    ]
    for package in smoke_targets:
        run([sys.executable, "tools/player_kit.py", "smoke", str(package)])
    run([sys.executable, "tools/check_package.py", *[str(path) for path in built]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
