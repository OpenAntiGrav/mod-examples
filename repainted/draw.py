#!/usr/bin/env python3
"""Draws the mod's pictures: block letters and chevrons, this repository's own."""

import pathlib
import struct
import zlib

LETTERS = {
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
}
NAVY, LIME, WHITE, CLEAR = (14, 22, 48, 255), (190, 255, 40, 255), (255, 255, 255, 255), (0, 0, 0, 0)


def png(path, width, height, pixel):
    rows = b"".join(
        b"\0" + bytes(c for x in range(width) for c in pixel(x, y)) for y in range(height)
    )

    def chunk(kind, data):
        crc = struct.pack(">I", zlib.crc32(kind + data))
        return struct.pack(">I", len(data)) + kind + data + crc

    head = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")
    )


def word(x, y, left, top, cell):
    """Whether the pixel is in the letters OAG drawn with `cell`-sized blocks."""
    column, row = (x - left) // cell, (y - top) // cell
    if not (0 <= row < 7 and 0 <= column < 17):
        return False
    letter, inside = divmod(column, 6)
    return inside < 5 and LETTERS["OAG"[letter]][row][inside] == "1"


def banner(width, height):
    cell = width // 19

    def pixel(x, y):
        if word(x, y, (width - 17 * cell) // 2, (height - 7 * cell) // 2, cell):
            return WHITE
        lean = abs(x - width // 2)
        band = (y + lean) // (width // 4)
        inside_word = abs(y - height // 2) < 5 * cell
        return LIME if band % 2 == 0 and not inside_word else NAVY

    return pixel


def logo(width, height):
    cell = height // 9

    def pixel(x, y):
        left = (width - 17 * cell) // 2
        if word(x, y, left, cell, cell):
            return WHITE
        if word(x - cell // 2, y - cell // 2, left, cell, cell):
            return LIME
        return CLEAR

    return pixel


art = pathlib.Path(__file__).parent / "art"
png(art / "banner.png", 256, 512, banner(256, 512))
png(art / "square.png", 512, 512, banner(512, 512))
png(art / "logo.png", 1024, 256, logo(1024, 256))
