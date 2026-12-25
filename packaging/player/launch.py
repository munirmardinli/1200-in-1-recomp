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
    if gui_start() and "--prepare" not in sys.argv[1:]:
        show_message(message.replace("wrong-input\n", ""))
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


def gui_start() -> bool:
    if os.environ.get("IN1200_GUI") == "1":
        return True
    if sys.platform == "darwin":
        return False
    return bool(
        os.environ.get("APPIMAGE")
        or os.environ.get("DISPLAY")
        or os.environ.get("WAYLAND_DISPLAY")
    )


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


def host_tool(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    for folder in ("/usr/bin", "/usr/local/bin", "/bin"):
        path = Path(folder) / name
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
    return ""


def show_linux_message(message: str) -> None:
    zenity = host_tool("zenity")
    if zenity:
        subprocess.run(
            [zenity, "--error", "--title=1200-in-1", "--text", message, "--no-wrap"],
            check=False,
        )
        return
    kdialog = host_tool("kdialog")
    if kdialog:
        subprocess.run([kdialog, "--title", "1200-in-1", "--error", message], check=False)


def show_message(message: str) -> None:
    if sys.platform == "darwin":
        show_mac_message(message)
        return
    show_linux_message(message)


def stored_rom(data: Path) -> str:
    recorded = data / "rom-path.txt"
    if not recorded.is_file():
        return ""
    rom = recorded.read_text(encoding="utf-8").strip()
    if not rom:
        return ""
    path = Path(rom).expanduser()
    return str(path) if path.is_file() else ""


def remember_rom(data: Path, rom: str) -> None:
    data.mkdir(parents=True, exist_ok=True)
    (data / "rom-path.txt").write_text(str(Path(rom).expanduser().resolve()) + "\n", encoding="utf-8")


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
    if not gui_start():
        return None
    if sys.platform == "darwin":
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
    zenity = host_tool("zenity")
    if zenity:
        return subprocess.Popen(
            [
                zenity,
                "--info",
                "--title=1200-in-1",
                "--text=Building the game from your ROM. The launcher opens when this finishes.",
                "--no-wrap",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    return None


def end_build_notice(notice: subprocess.Popen | None) -> None:
    if notice is None or notice.poll() is not None:
        return
    notice.terminate()
    try:
        notice.wait(timeout=2)
    except subprocess.TimeoutExpired:
        notice.kill()


def picker_folder(start: str) -> str:
    if not start:
        return ""
    path = Path(start).expanduser()
    if path.is_file():
        path = path.parent
    return str(path) if path.is_dir() else ""


def choose_mac_rom(start: str) -> str:
    location = ""
    folder = picker_folder(start)
    if folder:
        location = " default location POSIX file " + json_string(folder)
    result = subprocess.run(
        [
            "osascript",
            "-e",
            'POSIX path of (choose file with prompt "Choose your 1200-in-1 .nes dump"'
            + location
            + ")",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def choose_linux_rom(start: str) -> str:
    folder = picker_folder(start)
    filename = (folder + os.sep) if folder else ""
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    prefer_kde = any(name in desktop for name in ("kde", "plasma", "steam"))
    tools = ("kdialog", "zenity") if prefer_kde else ("zenity", "kdialog")
    if not any(host_tool(name) for name in tools):
        fail(
            "This computer needs zenity or kdialog to choose the ROM.\n"
            "Or start with --rom and the path to your .nes dump."
        )
    for name in tools:
        tool = host_tool(name)
        if not tool:
            continue
        if name == "kdialog":
            command = [
                tool,
                "--title",
                "1200-in-1",
                "--getopenfilename",
                folder or ".",
                "*.nes *.NES|NES ROM",
            ]
        else:
            command = [
                tool,
                "--file-selection",
                "--title=Choose your 1200-in-1 .nes dump",
                "--file-filter=NES ROM | *.nes *.NES",
            ]
            if filename:
                command.append("--filename=" + filename)
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            return ""
        chosen = result.stdout.strip()
        if chosen:
            return chosen
    return ""


def choose_rom(start: str = "") -> str:
    if sys.platform == "darwin":
        return choose_mac_rom(start)
    return choose_linux_rom(start)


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
    remember_rom(data, str(rom_path))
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


def resolve_rom(args: list[str], data: Path, prepare_only: bool) -> str:
    rom = rom_from_args(args)
    if rom:
        return rom
    stored = stored_rom(data)
    needs_build = prepare_only or not is_prepared(data)
    if stored and not needs_build:
        return stored
    recorded = ""
    recorded_file = data / "rom-path.txt"
    if recorded_file.is_file():
        recorded = recorded_file.read_text(encoding="utf-8").strip()
    if gui_start() and not prepare_only:
        chosen = choose_rom(stored or recorded)
        if not chosen:
            fail("No ROM chosen.")
        if Path(chosen).suffix.lower() != ".nes":
            fail("wrong-input\nChoose a 1200-in-1 .nes dump.")
        return chosen
    if stored:
        return stored
    if needs_build:
        fail(
            "wrong-input\nChoose your own 1200-in-1 .nes dump.\n"
            "Start the program and pick the .nes, or pass --rom and the path."
        )
    return ""


def main() -> int:
    args = sys.argv[1:]
    prepare_only = "--prepare" in args
    data = data_dir()
    rom = resolve_rom(args, data, prepare_only)
    if prepare_only or not is_prepared(data):
        prepare(rom)
    elif rom:
        remember_rom(data, rom)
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
