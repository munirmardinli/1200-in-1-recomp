#!/usr/bin/env python3
"""Build the native game from the player's own ROM.

  python3 tools/prepare.py --rom "/path/to/1200-in-1 (J) [p1].nes"
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE = "In1200Recomp"
sys.path.insert(0, str(ROOT / "tools"))
import host_env  # noqa: E402


def run(argv: list[str], cwd: Path | None = None) -> None:
    print("+ " + " ".join(argv), flush=True)
    subprocess.run(argv, cwd=cwd or ROOT, check=True)


def install_beside(binary: Path, dest_dir: Path) -> None:
    """Copy launcher assets and mods next to the prepared program.

    The launcher loads fonts and images from the executable folder. Copying
    only the binary leaves that folder empty, and the launcher UI cannot draw.
    """
    for name in ("assets", "mods"):
        src = binary.parent / name
        if not src.is_dir():
            if name == "assets":
                raise SystemExit(f"missing launcher assets beside {binary}")
            continue
        target = dest_dir / name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(src, target)


def find_built(build: Path) -> Path:
    names = [EXE, EXE + ".exe"]
    for name in names:
        direct = build / name
        if direct.is_file():
            return direct
        for path in build.rglob(name):
            if path.is_file() and os.access(path, os.X_OK):
                return path
    raise SystemExit(f"missing built program {EXE}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", required=True)
    parser.add_argument("--build-dir", default="")
    parser.add_argument("--prefix", default="")
    args = parser.parse_args()
    rom = Path(args.rom).expanduser().resolve()
    host_env.augment()
    cmake_bin = host_env.cmake()
    if not cmake_bin:
        raise SystemExit("cmake is required to build the game")
    python = host_env.python3() or sys.executable
    run([python, str(ROOT / "tools" / "verify_rom.py"), "--rom", str(rom)])
    build = Path(args.build_dir) if args.build_dir else ROOT / "build" / "game"
    generator = "Ninja" if shutil.which("ninja") else "Unix Makefiles"
    cmake = [
        cmake_bin, "-S", str(ROOT), "-B", str(build),
        "-G", generator,
        "-DCMAKE_BUILD_TYPE=Release",
        f"-DNESRECOMP_ROM={rom}",
        "-DNESRECOMP_BUILD_PROFILE=quick",
    ]
    run(cmake)
    jobs = str(os.cpu_count() or 4)
    run([cmake_bin, "--build", str(build), "--parallel", jobs, "--target", EXE])
    binary = find_built(build)
    binary.chmod(binary.stat().st_mode | 0o755)
    defaults = [python, str(ROOT / "tools" / "title_defaults.py"), "--binary"]
    if args.prefix:
        dest_dir = Path(args.prefix)
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / EXE
        shutil.copy2(binary, dest)
        dest.chmod(0o755)
        install_beside(binary, dest_dir)
        run(defaults + [str(dest)])
        print(dest)
    else:
        run(defaults + [str(binary)])
        print(binary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
