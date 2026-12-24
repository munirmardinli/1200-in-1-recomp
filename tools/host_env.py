"""Make compilers and SDL2 visible to a Finder or AppImage first start."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

MIN_PYTHON = (3, 11)


def _prepend_path(directory: str) -> None:
    if not directory or not Path(directory).is_dir():
        return
    current = os.environ.get("PATH", "")
    parts = current.split(os.pathsep) if current else []
    if directory in parts:
        return
    os.environ["PATH"] = directory + ((os.pathsep + current) if current else "")


def _prepend_var(name: str, directory: str) -> None:
    if not directory or not Path(directory).is_dir():
        return
    current = os.environ.get(name, "")
    parts = current.split(os.pathsep) if current else []
    if directory in parts:
        return
    os.environ[name] = directory + ((os.pathsep + current) if current else "")


def tool_prefixes() -> list[str]:
    prefixes: list[str] = []
    if sys.platform == "darwin":
        prefixes.extend(["/opt/homebrew", "/usr/local"])
    prefixes.extend(["/usr/local", "/usr"])
    seen: list[str] = []
    for prefix in prefixes:
        if prefix not in seen:
            seen.append(prefix)
    return seen


def augment() -> None:
    for prefix in reversed(tool_prefixes()):
        _prepend_path(str(Path(prefix) / "bin"))
        _prepend_var("CMAKE_PREFIX_PATH", prefix)
        _prepend_var("PKG_CONFIG_PATH", str(Path(prefix) / "lib" / "pkgconfig"))
        _prepend_var("PKG_CONFIG_PATH", str(Path(prefix) / "share" / "pkgconfig"))


def _python_version(executable: str) -> tuple[int, int] | None:
    try:
        out = subprocess.check_output(
            [executable, "-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        major, minor = out.split(".", 1)
        return int(major), int(minor)
    except (OSError, subprocess.CalledProcessError, ValueError):
        return None


def python3() -> str | None:
    augment()
    candidates: list[str] = []
    for name in ("python3", "python"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    for prefix in tool_prefixes():
        for name in ("python3", "python3.15", "python3.14", "python3.13", "python3.12", "python3.11"):
            path = Path(prefix) / "bin" / name
            if path.is_file():
                candidates.append(str(path))
    if sys.executable:
        candidates.append(sys.executable)
    seen: set[str] = set()
    for candidate in candidates:
        resolved = str(Path(candidate).resolve()) if Path(candidate).exists() else candidate
        if resolved in seen:
            continue
        seen.add(resolved)
        version = _python_version(candidate)
        if version and version >= MIN_PYTHON:
            return candidate
    return None


def cmake() -> str | None:
    augment()
    return shutil.which("cmake")
