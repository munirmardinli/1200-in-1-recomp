#!/usr/bin/env python3
"""Write this title's first-run window defaults beside the built program.

Fullscreen is a built-in display setting. Escape returns to the cartridge
list, so the menu key moves to F10. A marker keeps later player changes.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

MARKER = "title-defaults.txt"
MARKER_VALUE = "1"
SECTION_RE = re.compile(r"^\[(.+)]\s*$")
KEY_RE = re.compile(r"^([^=]+)=(.*)$")


def config_path(binary: Path) -> Path:
    return binary.resolve().parent / "config.ini"


def marker_path(binary: Path) -> Path:
    return binary.resolve().parent / MARKER


def parse_ini(text: str) -> list[tuple[str | None, str]]:
    rows: list[tuple[str | None, str]] = []
    section: str | None = None
    for line in text.splitlines():
        match = SECTION_RE.match(line.strip())
        if match:
            section = match.group(1)
        rows.append((section, line))
    return rows


def set_key(rows: list[tuple[str | None, str]], section: str, key: str, value: str) -> list[tuple[str | None, str]]:
    out: list[tuple[str | None, str]] = []
    found_section = False
    found_key = False
    insert_at = None
    for current, line in rows:
        if current == section:
            found_section = True
            match = KEY_RE.match(line)
            if match and match.group(1).strip().lower() == key.lower():
                out.append((current, f"{key} = {value}"))
                found_key = True
                continue
        if found_section and current != section and insert_at is None:
            insert_at = len(out)
        out.append((current, line))
    if found_key:
        return out
    addition = [(section, f"{key} = {value}")]
    if not found_section:
        if out and out[-1][1].strip():
            out.append((None, ""))
        out.append((section, f"[{section}]"))
        out.extend(addition)
        return out
    if insert_at is None:
        insert_at = len(out)
    out[insert_at:insert_at] = addition
    return out


def key_value(rows: list[tuple[str | None, str]], section: str, key: str) -> str | None:
    for current, line in rows:
        if current != section:
            continue
        match = KEY_RE.match(line)
        if match and match.group(1).strip().lower() == key.lower():
            return match.group(2).strip()
    return None


def render(rows: list[tuple[str | None, str]]) -> str:
    return "\n".join(line for _, line in rows).rstrip() + "\n"


def apply(binary: Path) -> Path:
    binary = binary.resolve()
    marker = marker_path(binary)
    config = config_path(binary)
    if marker.is_file() and marker.read_text(encoding="utf-8").strip() == MARKER_VALUE:
        return config
    if config.is_file():
        rows = parse_ini(config.read_text(encoding="utf-8"))
    else:
        rows = parse_ini(
            "[Display]\nFullscreen = 1\n\n[Keyboard.Shortcuts]\nmenu = F10\n"
        )
    rows = set_key(rows, "Display", "Fullscreen", "1")
    menu = key_value(rows, "Keyboard.Shortcuts", "menu")
    if menu is None or menu.lower() in {"escape", "esc"}:
        rows = set_key(rows, "Keyboard.Shortcuts", "menu", "F10")
    config.write_text(render(rows), encoding="utf-8")
    marker.write_text(MARKER_VALUE + "\n", encoding="utf-8")
    return config


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", required=True)
    args = parser.parse_args()
    path = apply(Path(args.binary))
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
