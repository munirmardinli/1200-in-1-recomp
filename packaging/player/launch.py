#!/usr/bin/env python3
"""Start or prepare 1200-in-1 from the Linux or macOS player kit.

The kit has no ROM and no compiled game. Prepare reads the player's own
.nes, generates the game on this computer, and writes the program under the
data folder. Play then starts that program.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

KIT = Path(os.environ["IN1200_KIT"]).resolve()
EXE = "In1200Recomp"
sys.path.insert(0, str(KIT / "tools"))
import host_env  # noqa: E402


def fail(message: str, code: int = 1) -> None:
    print(message, file=sys.stderr, flush=True)
    if launched_from_app() and "--prepare" not in sys.argv[1:]:
        show_mac_message(message.replace("wrong-input\n", ""))
    raise SystemExit(code)


def progress(value: float) -> None:
    print(f"{value:.2f}", flush=True)


def version() -> str:
    return (KIT / "VERSION").read_text(encoding="utf-8").strip()


def data_dir() -> Path:
    env = os.environ.get("RECOMPLAUNCHER_DATA", "").strip()
    if env:
        return Path(env).expanduser().resolve()
    appimage = os.environ.get("APPIMAGE", "").strip()
    if appimage:
        return Path(appimage).resolve().parent / "recompdata"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "1200-in-1-recomp"
    return Path.home() / ".local" / "share" / "1200-in-1-recomp"


def launched_from_app() -> bool:
    return sys.platform == "darwin" and os.environ.get("IN1200_GUI") == "1"


def json_string(message: str) -> str:
    return '"' + message.replace("\\", "\\\\").replace('"', '\\"') + '"'


def show_mac_message(message: str) -> None:
    if sys.platform != "darwin":
        return
    subprocess.run(
        [
            "osascript",
            "-e",
            "display dialog " + json_string(message) + ' buttons {"OK"} default button 1 with title "1200-in-1"',
        ],
        check=False,
    )


def stored_rom(data: Path) -> str:
    recorded = data / "rom-path.txt"
    if not recorded.is_file():
        return ""
    rom = recorded.read_text(encoding="utf-8").strip()
    if not rom:
        return ""
    path = Path(rom).expanduser()
    return str(path) if path.is_file() else ""


def ensure_launcher_assets(binary: Path) -> None:
    font = binary.parent / "assets" / "fonts" / "LatoLatin-Regular.ttf"
    if font.is_file():
        return
    built = binary.parent.parent / "game" / "assets"
    if not built.is_dir():
        return
    target = binary.parent / "assets"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(built, target)


def begin_build_notice() -> subprocess.Popen | None:
    if not launched_from_app():
        return None
    script = (
        "display dialog "
        + json_string(
            "Building the game from your ROM. The launcher opens when this finishes."
        )
        + ' buttons {"OK"} default button 1 with title "1200-in-1" giving up after 600'
    )
    return subprocess.Popen(
        ["osascript", "-e", script],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def end_build_notice(notice: subprocess.Popen | None) -> None:
    if notice is None or notice.poll() is not None:
        return
    notice.terminate()
    try:
        notice.wait(timeout=2)
    except subprocess.TimeoutExpired:
        notice.kill()


def choose_rom() -> str:
    if sys.platform != "darwin":
        return ""
    result = subprocess.run(
        [
            "osascript",
            "-e",
            'POSIX path of (choose file with prompt "Choose your 1200-in-1 .nes dump")',
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def rom_from_args(args: list[str]) -> str:
    rom = ""
    index = 0
    while index < len(args):
        arg = args[index]
        if arg in {"--rom", "--disc", "--game"} and index + 1 < len(args):
            rom = args[index + 1]
            index += 2
            continue
        if arg.startswith("--rom=") or arg.startswith("--disc=") or arg.startswith("--game="):
            rom = arg.split("=", 1)[1]
        index += 1
    return rom


def prepared_binary(data: Path) -> Path:
    return data / "kit" / "build" / "release" / EXE


def is_prepared(data: Path) -> bool:
    marker = data / "prepared.txt"
    binary = prepared_binary(data)
    if not marker.is_file() or not binary.is_file():
        return False
    return marker.read_text(encoding="utf-8").strip() == version()


def ignore_kit_copy(directory: str, names: list[str]) -> set[str]:
    skipped = {
        name
        for name in names
        if name in {".git", "__pycache__"} or name.endswith(".pyc")
    }
    if Path(directory).resolve() == KIT:
        skipped.update(name for name in names if name in {"build", "dist", "game"})
    return skipped


def copy_kit(destination: Path) -> None:
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(KIT, destination, ignore=ignore_kit_copy, symlinks=True)


def require_tool(name: str) -> str:
    host_env.augment()
    found = shutil.which(name)
    if not found:
        fail(
            f"This computer needs {name} to build the game on the first start.\n"
            "macOS: xcode-select --install, then brew install cmake ninja sdl2 python\n"
            "Linux / Steam Deck: install cmake, ninja, a C compiler, Python 3.11 or newer, and SDL2."
        )
    return found


def prepare(rom: str) -> Path:
    if not rom:
        fail("wrong-input\nChoose your own 1200-in-1 .nes dump.")
    rom_path = Path(rom).expanduser()
    if not rom_path.is_file():
        fail(f"wrong-input\nROM not found: {rom}")
    host_env.augment()
    require_tool("cmake")
    python = host_env.python3()
    if not python:
        fail(
            "This computer needs Python 3.11 or newer to build the game on the first start.\n"
            "macOS: brew install python\n"
            "Linux / Steam Deck: install Python 3.11 or newer."
        )
    data = data_dir()
    data.mkdir(parents=True, exist_ok=True)
    progress(0.05)
    kit = data / "kit"
    copy_kit(kit)
    progress(0.15)
    print("Building the game from your ROM. This runs once.", flush=True)
    notice = begin_build_notice()
    command = [
        python,
        str(kit / "tools" / "prepare.py"),
        "--rom",
        str(rom_path.resolve()),
        "--build-dir",
        str(kit / "build" / "game"),
        "--prefix",
        str(kit / "build" / "release"),
    ]
    try:
        result = subprocess.run(command, cwd=kit, capture_output=True, text=True)
    finally:
        end_build_notice(notice)
    if result.stdout:
        print(result.stdout, end="", flush=True)
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr, flush=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        tail = "\n".join(detail[-12:])
        message = "The game could not be built from that ROM."
        if tail:
            message += "\n\n" + tail
        fail(message)
    binary = prepared_binary(data)
    if not binary.is_file():
        fail(f"missing built program: {binary}")
    binary.chmod(0o755)
    (data / "rom-path.txt").write_text(str(rom_path.resolve()) + "\n", encoding="utf-8")
    (data / "prepared.txt").write_text(version() + "\n", encoding="utf-8")
    progress(1.0)
    return binary


def play_args(args: list[str], data: Path) -> list[str]:
    rom = rom_from_args(args)
    if not rom:
        stored = data / "rom-path.txt"
        if stored.is_file():
            rom = stored.read_text(encoding="utf-8").strip()
    kept: list[str] = []
    if rom:
        kept.append(rom)
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--prepare":
            index += 1
            continue
        if arg in {"--rom", "--disc", "--game"}:
            index += 2
            continue
        if arg.startswith("--rom=") or arg.startswith("--disc=") or arg.startswith("--game="):
            index += 1
            continue
        kept.append(arg)
        index += 1
    return kept


def main() -> int:
    args = sys.argv[1:]
    prepare_only = "--prepare" in args
    rom = rom_from_args(args)
    data = data_dir()
    if not rom:
        rom = stored_rom(data)
    if not rom and not prepare_only and not is_prepared(data) and launched_from_app():
        rom = choose_rom()
        if not rom:
            fail("No ROM chosen.")
    if prepare_only or not is_prepared(data):
        prepare(rom)
    if prepare_only:
        return 0
    binary = prepared_binary(data)
    if not binary.is_file():
        fail("The game is not built yet. Choose your ROM and set the game up first.")
    defaults = data / "kit" / "tools" / "title_defaults.py"
    if defaults.is_file():
        subprocess.run([sys.executable, str(defaults), "--binary", str(binary)], check=False)
    ensure_launcher_assets(binary)
    os.chdir(binary.parent)
    os.execv(str(binary), [str(binary), *play_args(args, data)])
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
