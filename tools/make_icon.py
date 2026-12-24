#!/usr/bin/env python3
"""Draw the title icon and write PNG and ICO sources.

The artwork is original. It does not use Nintendo marks or cartridge photos.
"""
from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SIZE = 1024


def write_png(path: Path, width: int, height: int, rgba: bytes) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    raw = b"".join(b"\x00" + rgba[y * width * 4:(y + 1) * width * 4] for y in range(height))
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def put(pixels: bytearray, size: int, x: int, y: int, color: tuple[int, int, int, int]) -> None:
    if not (0 <= x < size and 0 <= y < size):
        return
    i = (y * size + x) * 4
    sr, sg, sb, sa = color
    if sa <= 0:
        return
    if sa >= 255 or pixels[i + 3] == 0:
        pixels[i:i + 4] = bytes((sr, sg, sb, sa if pixels[i + 3] == 0 else 255))
        if pixels[i + 3] == 0:
            pixels[i + 3] = sa
        return
    inv = 255 - sa
    pixels[i] = (sr * sa + pixels[i] * inv) // 255
    pixels[i + 1] = (sg * sa + pixels[i + 1] * inv) // 255
    pixels[i + 2] = (sb * sa + pixels[i + 2] * inv) // 255
    pixels[i + 3] = 255


def rounded_alpha(x: float, y: float, size: int, radius: float) -> float:
    dx = min(x, size - 1 - x)
    dy = min(y, size - 1 - y)
    if dx >= radius or dy >= radius:
        return 1.0
    cx = radius if x < radius else size - 1 - radius
    cy = radius if y < radius else size - 1 - radius
    dist = math.hypot(x - cx, y - cy)
    if dist <= radius - 1.2:
        return 1.0
    if dist >= radius + 0.4:
        return 0.0
    return max(0.0, min(1.0, (radius + 0.4 - dist) / 1.6))


DIGITS = {
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "0": ["111", "101", "101", "101", "111"],
}


def draw_label(pixels: bytearray, size: int) -> None:
    scale = max(2, size // 64)
    text = "1200"
    width = len(text) * 4 * scale
    left = (size - width) // 2
    top = int(size * 0.72)
    for n, ch in enumerate(text):
        for ry, row in enumerate(DIGITS[ch]):
            for rx, bit in enumerate(row):
                if bit != "1":
                    continue
                for yy in range(scale):
                    for xx in range(scale):
                        put(pixels, size, left + n * 4 * scale + rx * scale + xx,
                            top + ry * scale + yy, (244, 214, 92, 255))


def render(size: int) -> bytes:
    pixels = bytearray(size * size * 4)
    radius = size * 0.18
    for y in range(size):
        for x in range(size):
            alpha = rounded_alpha(x + 0.5, y + 0.5, size, radius)
            if alpha <= 0:
                continue
            t = y / size
            put(pixels, size, x, y, (
                int(18 + 10 * (1 - t)),
                int(28 + 18 * (1 - t)),
                int(46 + 28 * (1 - t)),
                int(255 * alpha),
            ))
    # Cartridge body
    left, top = int(size * 0.22), int(size * 0.16)
    right, bot = int(size * 0.78), int(size * 0.66)
    for y in range(top, bot):
        for x in range(left, right):
            edge = x in {left, right - 1} or y in {top, bot - 1}
            put(pixels, size, x, y, (232, 214, 168, 255) if not edge else (92, 64, 36, 255))
    # Label window
    ll, lt = int(size * 0.30), int(size * 0.24)
    rr, bb = int(size * 0.70), int(size * 0.50)
    for y in range(lt, bb):
        for x in range(ll, rr):
            put(pixels, size, x, y, (36, 92, 78, 255))
    # Grid of tiny tiles suggesting a menu of games
    step = max(4, size // 28)
    for gy in range(lt + step, bb - step, step):
        for gx in range(ll + step, rr - step, step):
            shade = 70 + ((gx + gy) // step) % 3 * 18
            for yy in range(step - 2):
                for xx in range(step - 2):
                    put(pixels, size, gx + xx, gy + yy, (shade, 168, 132, 255))
    draw_label(pixels, size)
    return bytes(pixels)


def write_ico(path: Path, png_by_size: dict[int, bytes]) -> None:
    sizes = sorted(png_by_size)
    offset = 6 + 16 * len(sizes)
    entries = []
    payload = b""
    for size in sizes:
        data = png_by_size[size]
        dim = 0 if size >= 256 else size
        entries.append(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset))
        payload += data
        offset += len(data)
    path.write_bytes(struct.pack("<HHH", 0, 1, len(sizes)) + b"".join(entries) + payload)


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    write_png(ASSETS / "icon-1024.png", SIZE, SIZE, render(SIZE))
    preview = render(512)
    for name in ("nesrecomp.png", "icon.png", "In1200Recomp.png"):
        write_png(ASSETS / name, 512, 512, preview)
    ico_pngs = {}
    for size in (16, 32, 48, 64, 128, 256):
        tmp = ASSETS / f".icon-{size}.png"
        write_png(tmp, size, size, render(size))
        ico_pngs[size] = tmp.read_bytes()
        tmp.unlink()
    write_ico(ASSETS / "nesrecomp.ico", ico_pngs)
    print(ASSETS / "icon.png")


if __name__ == "__main__":
    main()
