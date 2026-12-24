#!/usr/bin/env python3
"""Check that a dump is the 1200-in-1 mapper 227 cartridge."""
from __future__ import annotations

import argparse
import zlib
from pathlib import Path

KNOWN_FILE_CRC32 = {0x6C78DF22}
KNOWN_PAYLOAD_CRC32 = {0x4962C024}
KNOWN_SIZE = 524304


def mapper_of(header: bytes) -> int:
    mapper = (header[6] >> 4) | (header[7] & 0xF0)
    if header[7] & 0x0C == 0x08:
        mapper |= (header[8] & 0x0F) << 8
    return mapper


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--allow-other-dump", action="store_true")
    args = parser.parse_args()
    raw = args.rom.read_bytes()
    if len(raw) < 16 or raw[:4] != b"NES\x1a":
        raise SystemExit("Expected an iNES cartridge image")
    mapper = mapper_of(raw)
    if mapper != 227:
        raise SystemExit(f"1200-in-1: mapper 227 required, received mapper {mapper}")
    start = 16 + (512 if raw[6] & 4 else 0)
    payload = raw[start:]
    file_crc = zlib.crc32(raw) & 0xFFFFFFFF
    payload_crc = zlib.crc32(payload) & 0xFFFFFFFF
    known = (
        len(raw) == KNOWN_SIZE
        and file_crc in KNOWN_FILE_CRC32
        and payload_crc in KNOWN_PAYLOAD_CRC32
    )
    if not known and not args.allow_other_dump:
        raise SystemExit(
            "1200-in-1: this build is qualified for "
            f"CRC32 {next(iter(KNOWN_FILE_CRC32)):08X}, size {KNOWN_SIZE}; "
            f"received CRC32 {file_crc:08X}, size {len(raw)}. "
            "Pass --allow-other-dump only for a local experiment."
        )
    kind = "qualified" if known else "unqualified"
    print(f"1200-in-1: {kind} mapper 227 dump ({file_crc:08X})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
