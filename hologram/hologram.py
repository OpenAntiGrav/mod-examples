#!/usr/bin/env python3
"""Writes tracks/hologram.track.toml from checkpoint-circuit's loop: adds a shimmering wall and a
sign over the start straight, both naming the mod's `hologram` shader (`oag_shader`), and the two
pictures they show (the material's own, which is all a machine without the shader draws).

Plain Python 3, no Blender. Run from anywhere; OAG_ADDON_DIR names the add-on's parent directory
(default: the engine checkout this repository is mounted in as assets/mods/examples)."""

import os
import struct
import sys
import types
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.environ.get("OAG_ADDON_DIR", os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "scripts", "blender")))
pkg = types.ModuleType("oag_track")
pkg.__path__ = [os.path.join(ADDON, "oag_track")]  # the add-on's readers, without its bpy half
sys.modules["oag_track"] = pkg
from oag_track import model, trackfile  # noqa: E402


def png(path, width, height, pixel):
    raw = b"".join(b"\0" + b"".join(bytes(pixel(x, y)) for x in range(width)) for y in range(height))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    head = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def wall_pixel(x, y):
    """A 256x128 tile: a lattice of diamonds on dark blue."""
    d = (abs(((x + y) % 64) - 32), abs(((x - y) % 64) - 32))
    edge = min(d) < 3
    frame = y < 6 or y > 121
    if edge or frame:
        return (80, 220, 255, 255)
    return (10, 30, 70, 255)


def sign_pixel(x, y):
    """A 256x96 picture: three chevrons pointing down the road in a frame."""
    frame = x < 6 or x > 249 or y < 6 or y > 89
    chevron = any(abs(abs(y - 48) + (x - at) - 0) < 8 and 16 < y < 80 for at in (70, 130, 190))
    if frame or chevron:
        return (255, 200, 60, 255)
    return (20, 10, 50, 255)


def quad(name, corners, uvs, normal, texture):
    return model.ArtMesh(
        name=name,
        positions=corners,
        normals=[normal] * 4,
        texcoords=uvs,
        colours=[(1.0, 1.0, 1.0, 1.0)] * 4,
        indices=[0, 1, 2, 0, 2, 3],
        texture=texture,
        culled=False,
        shadow="none",
        shader="hologram",
    )


source = os.path.join(HERE, "..", "checkpoint-circuit", "tracks", "checkpoint-circuit.track.toml")
track = trackfile.read(source)
track.id, track.title = "hologram", "Hologram Circuit"
track.notes = ["checkpoint-circuit's loop with a shimmering wall and a sign on the start straight (chosen, not measured)"]
png(os.path.join(HERE, "tracks", "hologram_wall.png"), 256, 128, wall_pixel)
png(os.path.join(HERE, "tracks", "hologram_sign.png"), 256, 96, sign_pixel)
wall_tex, sign_tex = len(track.art.textures), len(track.art.textures) + 1
track.art.textures += [model.Texture(image="hologram_wall.png"), model.Texture(image="hologram_sign.png")]

# The start straight runs down -x at z = -900; +z is the craft's left.
x0, x1, z, y0, y1 = 130.0, -150.0, -864.0, 6.0, 38.0
repeat = (x0 - x1) / 64.0
track.art.meshes.append(
    quad(
        "hologram wall",
        [(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)],
        [(0.0, 0.0), (repeat, 0.0), (repeat, 1.0), (0.0, 1.0)],
        (0.0, 0.0, -1.0),
        wall_tex,
    )
)
x, half, low, high = -40.0, 34.0, 17.0, 42.0
track.art.meshes.append(
    quad(
        "hologram sign",
        [(x, high, -900.0 + half), (x, high, -900.0 - half), (x, low, -900.0 - half), (x, low, -900.0 + half)],
        [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        (1.0, 0.0, 0.0),
        sign_tex,
    )
)
trackfile.write(track, os.path.join(HERE, "tracks", "hologram.track.toml"))
print("wrote tracks/hologram.track.toml")
