"""Headless: Switchyard, a loop with three forks, each opened and shut by something else. Built
with the OAG add-on; it borrows nothing from a disc.

- **the points** (yellow, first straight): by lap. One way is open on odd laps, the other on even
  ones, counted by the leader (`[[channels.send]]`, `leader_lap`).
- **the siding** (cyan, first straight): by the clock. Its gate opens 20 seconds after GO and every
  30 after that, and shuts again ten seconds later (`go`).
- **the yard** (orange, second straight): by a place on the road. Whoever drives over the switch, on
  the right half of the bend before it, opens its gate, and whoever leaves the yard shuts it. The
  mod's module (guest/) shuts it at once where the craft on the switch is in the lead.

A frame over each fork has a board for each way: a green arrow, or a red cross. It turns with the
gate, as a picture of the same animation (`oag_anim`), so that it can never say anything else.
Each gate stands still for five seconds before it takes the road, so that nobody runs into one that
was open when they came to the fork, and opens at once. It gives way to whoever is shut in all the
same after four. The keys of a gate say one way; the
other is the same keys backwards (`oag_on`, `oag_off`).

Everything here is chosen, not measured. Rebuild into tracks/ with Blender 4.2+:

    blender -b --factory-startup --python-exit-code 1 --python switchyard.py -- tracks

OAG_ADDON_DIR names the add-on's parent directory (default: the engine checkout this repo is
mounted in as assets/mods/examples, i.e. ../../../../scripts/blender from here).
"""

import json
import math
import os
import sys

ADDON = os.environ.get(
    "OAG_ADDON_DIR",
    os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "scripts", "blender")),
)
sys.path.insert(0, ADDON)
import bpy
from mathutils import Vector

import oag_track
from moving_parts import COLOURS, box, key, mesh_object
from oag_track import derive, f32, scene
from oag_track.model import Path, SplinePoint

out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)

# Two straights joined by half circles, Blender's x/y. The first straight runs along +x at y = 0.
STRAIGHT, RADIUS, SPACING = 1300.0, 450.0, 20.0
HALF, BRANCH_HALF, WALL = 28.0, 20.0, 12.0
# How far out a branch runs, and how long it takes to get there.
OFFSET, EASE = 84.0, 260.0
# A gate is high enough to hide the road behind it, and sinks into the ground, `SINK` down.
GATE_HIGH, SINK = 36.0, 37.0
# The frame over the mouth of a fork: its beam, the boards on it, and how far right of the line the
# board for the branch and the one for the main way hang.
MOUTH = 3
BEAM, BOARD, BOARD_WIDE = (27.0, 31.0), (32.0, 58.0), 34.0
BOARDS = {False: -15.0, True: 22.0}
# A gate stands for `STILL` seconds before it takes the road and needs `MOVES` to cross it.
STILL, MOVES = 5.0, 1.5
MOD = "oag.switchyard/"

COLOURS.update(
    {
        "road": (0.10, 0.11, 0.13, 1.0),
        "branch": (0.07, 0.10, 0.16, 1.0),
        "wall": (0.22, 0.24, 0.29, 1.0),
        "points": (0.90, 0.55, 0.02, 1.0),
        "siding": (0.02, 0.60, 0.75, 1.0),
        "yard": (0.95, 0.20, 0.02, 1.0),
        "go": (0.02, 0.65, 0.12, 1.0),
        "stop": (0.85, 0.01, 0.02, 1.0),
        "sign": (1.6, 1.6, 1.6, 1.0),
        "white": (0.80, 0.82, 0.85, 1.0),
        "ground": (0.05, 0.06, 0.08, 1.0),
    }
)


class Fork:
    """A branch beside a straight, from ring point `first` to `last`."""

    def __init__(self, name, start, end):
        self.name, self.start, self.end = name, Vector(start), Vector(end)

    def on_ring(self, nearest):
        self.first, self.last = nearest(self.start), nearest(self.end)

    def offset(self, along):
        """How far the branch is out, `along` units into the fork."""
        long = (self.end - self.start).length
        ease = lambda t: (lambda c: c * c * (3.0 - 2.0 * c))(min(1.0, max(0.0, t)))
        return OFFSET * min(ease(along / EASE), ease((long - along) / EASE))


POINTS = Fork("points", (-1200, 0, 0), (-150, 0, 0))
SIDING = Fork("siding", (100, 0, 0), (1200, 0, 0))
YARD = Fork("yard", (500, 2 * RADIUS, 0), (-1000, 2 * RADIUS, 0))
FORKS = (POINTS, SIDING, YARD)
LAP_LINE = Vector((1000.0, 2 * RADIUS, 0.0))


def ring_polyline():
    pts = [Vector((-STRAIGHT + 2 * STRAIGHT * k / 260, 0.0, 0.0)) for k in range(260)]
    bend = lambda x, start: [
        Vector((x + RADIUS * math.cos(a), RADIUS + RADIUS * math.sin(a), 0.0))
        for a in (start + math.pi * k / 90 for k in range(90))
    ]
    pts += bend(STRAIGHT, -math.pi / 2)
    pts += [Vector((STRAIGHT - 2 * STRAIGHT * k / 260, 2 * RADIUS, 0.0)) for k in range(260)]
    return pts + bend(-STRAIGHT, math.pi / 2)


bpy.ops.wm.read_factory_settings(use_empty=True)
oag_track.register()
ctx = bpy.context
sc = ctx.scene
sc.render.fps, sc.render.fps_base = 30, 1.0
sc.frame_start, sc.frame_end = 1, 1 + round((STILL + MOVES) * 30)
sc.oag_track_id = "switchyard"
sc.oag_track_title = "Switchyard"
sc.oag_track_notes = "example: three forks, switched by lap, by the clock and by a place on the road"

ring_fmt = [scene.to_format(tuple(p)) for p in ring_polyline()]
length = sum(math.dist(ring_fmt[i], ring_fmt[(i + 1) % len(ring_fmt)]) for i in range(len(ring_fmt)))
N = round(length / SPACING)
ring = derive.build_path(derive.resample_closed(ring_fmt, N), HALF).points
AT = [Vector(scene.to_blender(q.pos)) for q in ring]
RIGHT = [Vector(scene.to_blender(q.lateral)) for q in ring]
ALONG = [Vector(scene.to_blender(q.tangent)) for q in ring]
UP = Vector((0.0, 0.0, 1.0))
nearest = lambda v: min(range(N), key=lambda i: (AT[i] - v).length)
for fork in FORKS:
    fork.on_ring(nearest)
spacing = lambda points: max(f32.dist(points[i].pos, points[i + 1].pos) for i in range(len(points) - 1))


def branch_points(fork):
    """The branch's own line, between two points of the ring that are its ends bit for bit."""
    a, b = AT[fork.first], AT[fork.last]
    along, right = (b - a).normalized(), RIGHT[fork.first]
    long = (b - a).length
    dense = [a + along * (long * k / 2000) + right * fork.offset(long * k / 2000) for k in range(2001)]
    travelled = [0.0]
    for k in range(2000):
        travelled.append(travelled[-1] + (dense[k + 1] - dense[k]).length)
    count = round(travelled[-1] / SPACING) + 1
    spots, k = [], 0
    for i in range(count):
        want = travelled[-1] * i / (count - 1)
        while k < 2000 and travelled[k + 1] < want:
            k += 1
        spots.append(dense[min(k, 2000)])
    pos = [tuple(f32.r(c) for c in scene.to_format(tuple(p))) for p in spots]
    first, last = ring[fork.first], ring[fork.last]
    bound = f32.r(BRANCH_HALF * derive.AI_FRACTION)
    points = []
    for i, p in enumerate(pos):
        before = pos[i - 1] if i else ring[fork.first - 1].pos
        after = pos[i + 1] if i + 1 < count else ring[(fork.last + 1) % N].pos
        forward = f32.unit(f32.sub(after, before))
        lateral = f32.unit(f32.cross(forward, derive.WORLD_UP))
        up = f32.unit(f32.cross(lateral, forward))
        points.append(
            SplinePoint(
                pos=p,
                tangent=forward,
                down=tuple(-c for c in up),
                lateral=lateral,
                progress=f32.r(first.progress + (last.progress - first.progress) * i / (count - 1)),
                half_width_left=BRANCH_HALF,
                half_width_right=BRANCH_HALF,
                ai_bound_left=-bound,
                ai_bound_right=bound,
                racing_line=0.0,
                section_id=0xFF,
                flags=0,
                light_scale=(255, 255, 255, 255),
            )
        )
    points[0], points[-1] = first, last
    return points


# Three paths for each fork: the main way, the branch, and the road on to the next fork. Junction
# 2k is where fork k splits, 2k + 1 where it joins again.
paths, junctions = [], []
for k, fork in enumerate(FORKS):
    following = FORKS[(k + 1) % len(FORKS)].first + (N if k + 1 == len(FORKS) else 0)
    main = ring[fork.first : fork.last + 1]
    branch = branch_points(fork)
    on = [ring[i % N] for i in range(fork.last + 1, following)]
    split, join = 2 * k, 2 * k + 1
    paths += [
        Path(main, spacing(main), entry=split, exit=join),
        Path(branch, spacing(branch), entry=split, exit=join),
        Path(on, spacing(on), entry=join, exit=(split + 2) % (2 * len(FORKS))),
    ]
    junctions += [
        {"prev": [(3 * k - 1) % (3 * len(FORKS)), -1], "next": [3 * k, 3 * k + 1]},
        {"prev": [3 * k, 3 * k + 1], "next": [3 * k + 2, -1]},
    ]
for i, path in enumerate(paths):
    scene.make_spline_object(sc, path, i)
sc["oag_junctions"] = json.dumps(junctions)

lap = nearest(LAP_LINE)
scene.make_start_object(ctx, derive.start_frame([ring[(lap + i) % N] for i in range(N)]))


def fork_at(i):
    """How far out a branch is at ring point `i`, and its fork; 0 where there is none."""
    for fork in FORKS:
        if fork.first <= i <= fork.last:
            return fork.offset((AT[i] - AT[fork.first]).length), fork
    return 0.0, None


def strip(name, rows, kind, colour, closed=False, both=False):
    """A floor or a wall through `rows` of two points each, as collision and as its picture."""
    rows = rows + [rows[0]] if closed else rows
    verts = [v for row in rows for v in row]
    faces = [(k, k + 1, k + 3, k + 2) for k in range(0, len(verts) - 2, 2)]
    if both:
        faces += [tuple(reversed(face)) for face in faces]
    mesh_object(ctx, name, verts, faces, kind=kind)
    mesh_object(ctx, f"{name} picture", verts, faces, colour=colour, bands=kind == "floor")


left = [AT[i] - RIGHT[i] * HALF for i in range(N)]
outer = [max(HALF, fork_at(i)[0] + BRANCH_HALF) if fork_at(i)[1] else HALF for i in range(N)]
right = [AT[i] + RIGHT[i] * outer[i] for i in range(N)]
strip("road", list(zip(left, right)), "floor", "road", closed=True)
strip("left wall", [(p + UP * WALL, p) for p in left], "wall", "wall", closed=True)
strip("right wall", [(p, p + UP * WALL) for p in right], "wall", "wall", closed=True)
for fork in FORKS:
    # A solid island between the two roads, from where there is room for one.
    apart = [i for i in range(fork.first, fork.last + 1) if fork_at(i)[0] >= HALF + BRANCH_HALF + 3.0]
    near = [AT[i] + RIGHT[i] * HALF for i in apart]
    far = [AT[i] + RIGHT[i] * (fork_at(i)[0] - BRANCH_HALF) for i in apart]
    walls = {"left": near, "right": far, "nose": [near[0], far[0]], "tail": [near[-1], far[-1]]}
    for side, row in walls.items():
        strip(f"{fork.name} island {side}", [(p, p + UP * WALL) for p in row], "wall", fork.name, both=True)
    top = [p + UP * WALL for pair in zip(near, far) for p in pair]
    faces = [(k, k + 1, k + 3, k + 2) for k in range(0, len(top) - 2, 2)]
    mesh_object(ctx, f"{fork.name} island top", top, faces, colour="wall")
    fork.gate = apart[1]
    # The road says which fork it is: a line in its colour down each way and across the mouth.
    for name, at, wide in (("main", 0.0, 2.0), ("branch", OFFSET, 2.0)):
        verts, faces = [], []
        for i in (i for i in apart if fork_at(i)[0] >= OFFSET - 1e-3):
            k = len(verts)
            mid = AT[i] + RIGHT[i] * at + UP * 0.12
            verts += [mid + RIGHT[i] * s * wide + ALONG[i] * a for a in (-5, 5) for s in (-1, 1)]
            faces.append((k, k + 1, k + 3, k + 2))
        mesh_object(ctx, f"{fork.name} {name} line", verts, faces, colour=fork.name)


ARROW = [[(-2.4, -10), (2.4, -10), (2.4, 2), (-2.4, 2)], [(-8, 1), (8, 1), (0, 11)]]
CROSS = [[(-11.5, -8), (-8, -11.5), (11.5, 8), (8, 11.5)], [(8, -11.5), (11.5, -8), (-8, 11.5), (-11.5, 8)]]


def board(name, fork, branch, faces):
    """A board over the mouth of `fork` for one way of it, with `faces` ("go" or "stop") on its
    front and its back."""
    i = fork.first + MOUTH
    centre = AT[i] + RIGHT[i] * BOARDS[branch] + UP * (sum(BOARD) / 2)
    high = (BOARD[1] - BOARD[0]) / 2
    v, f = box(centre, ALONG[i], RIGHT[i], 0.8, BOARD_WIDE, -high, high)
    frame = mesh_object(ctx, f"{name} board", v, f, colour="wall", origin=centre)
    for face, side in zip(faces, (1.0, -1.0)):
        # An arrow points down at its road: the branch's lies to the right of the board.
        lean = math.radians((-135 if branch else 180) if face == "go" else 0)

        def spot(x, y, out):
            x, y = x * math.cos(lean) - y * math.sin(lean), x * math.sin(lean) + y * math.cos(lean)
            return centre + (RIGHT[i] * x - ALONG[i] * out) * side + UP * y

        wide = BOARD_WIDE / 2 - 1
        ground = [centre + (RIGHT[i] * x - ALONG[i] * 0.6) * side + UP * y
                  for x, y in ((-wide, 1 - high), (wide, 1 - high), (wide, high - 1), (-wide, high - 1))]
        mesh_object(ctx, f"{name} board {face}", ground, [(0, 1, 2, 3)], colour=face, origin=centre, parent=frame)
        verts, polygons = [], []
        for shape in ARROW if face == "go" else CROSS:
            polygons.append(tuple(range(len(verts), len(verts) + len(shape))))
            verts += [spot(x, y, 0.9) for x, y in shape]
        mesh_object(ctx, f"{name} sign {face}", verts, polygons, colour="sign", origin=centre, parent=frame)
    return frame


def gate(name, fork, branch, starts_shut, on, off):
    """A gate across one way of `fork`. Shut at its first key and open at its last where it
    `starts_shut`, else the reverse; it is told by the channels `on` and `off`. It sinks
    into the road."""
    i = fork.gate
    half = (BRANCH_HALF if branch else HALF) + 1.0
    centre = AT[i] + RIGHT[i] * (fork_at(i)[0] if branch else 0.0)
    away = UP * -SINK
    rest = Vector((0, 0, 0)) if starts_shut else away
    verts, faces = box(centre + rest, ALONG[i], RIGHT[i], 3.0, 2 * half, 0.0, GATE_HIGH)
    wall = mesh_object(ctx, name, verts, faces, kind="wall", origin=centre + rest)
    # Stripes across it, in the fork's colour and white.
    stripes = 8
    for n in range(stripes):
        at = centre + rest + RIGHT[i] * (half * (2 * n + 1 - stripes) / stripes)
        v, f = box(at, ALONG[i], RIGHT[i], 3.4, 2 * half / stripes, 0.4, GATE_HIGH + 0.2)
        mesh_object(ctx, f"{name} picture {n}", v, f, colour=("white", fork.name)[n % 2], origin=centre + rest, parent=wall)
    shut, open_ = centre, centre + away
    keys = ((0, shut), (MOVES, open_), (MOVES + STILL, open_)) if starts_shut else (
        (0, open_), (STILL, open_), (STILL + MOVES, shut))
    sign = board(name, fork, branch, ("stop", "go") if starts_shut else ("go", "stop"))
    for seconds, place in keys:
        key(wall, seconds, place)
        sign.rotation_euler.z = 0.0 if place == keys[0][1] else math.pi
        sign.keyframe_insert("rotation_euler", frame=1 + round(seconds * 30))
    # A picture that is not a child of the wall takes the wall's animation by name, with the same
    # settings, and so does each piece of it.
    for piece in (sign, *sign.children):
        piece["oag_anim"] = wall.name
    # A craft that set out for this way before the order finds it shut. It need not wait long.
    for moves in (wall, sign, *sign.children):
        moves.oag_loop, moves.oag_on, moves.oag_off = "clamp", MOD + on, MOD + off
        moves.oag_gives_way = 4.0


gate("points main", POINTS, False, False, "points-branch", "points-main")
gate("points branch", POINTS, True, True, "points-branch", "points-main")
gate("siding", SIDING, True, True, "siding-open", "siding-shut")
gate("yard", YARD, True, True, "yard-open", "yard-shut")
for fork in (SIDING, YARD):
    board(f"{fork.name} main", fork, False, ("go", "go"))


def trigger(name, i, right, wide, emits):
    """A box across the road at ring point `i`, `wide` across, its middle `right` of the line."""
    centre = AT[i] + RIGHT[i] * right
    verts, faces = box(centre, ALONG[i], RIGHT[i], 24.0, wide, -5.0, 30.0)
    shape = mesh_object(ctx, name, verts, faces, kind=None, colour="white")
    for o in sc.objects:
        o.select_set(False)
    shape.select_set(True)
    ctx.view_layer.objects.active = shape
    assert bpy.ops.oag.trigger_from_mesh() == {"FINISHED"}
    made = next(o for o in sc.objects if o.get("oag_kind") == "trigger" and o.name.endswith(name))
    made.oag_emit = MOD + emits
    bpy.data.objects.remove(shape)
    return made


SWITCH = nearest(Vector((STRAIGHT + RADIUS * math.cos(math.pi / 5), RADIUS + RADIUS * math.sin(math.pi / 5), 0)))
switch = trigger("yard switch", SWITCH, HALF / 2, HALF, "yard-open")
switch["mod_switch"] = 1
leaves = YARD.last - round((EASE + 40) / SPACING)
trigger("yard exit", leaves, OFFSET, 2 * BRANCH_HALF, "yard-shut")
# The switch: a plate on the right half of the road.
v, f = [], []
for k in range(4):
    mid = AT[SWITCH] + ALONG[SWITCH] * (k * 7 - 10.5) + RIGHT[SWITCH] * (HALF / 2)
    n = len(v)
    v += [mid + RIGHT[SWITCH] * (s * (HALF / 2 - 2)) + ALONG[SWITCH] * a + UP * 0.15 for a in (-2.4, 2.4) for s in (-1, 1)]
    f.append((n, n + 1, n + 3, n + 2))
mesh_object(ctx, "switch plate", v, f, colour="yard")

# A frame over each fork's mouth, in its colour, that carries the boards.
for fork in FORKS:
    i = fork.first + MOUTH
    for name, r, wide, low, high in (
        ("left post", -HALF - 4, 4, 0, BEAM[1]),
        ("right post", HALF + 13, 4, 0, BEAM[1]),
        ("beam", 4.5, 2 * HALF + 21, *BEAM),
    ):
        v, f = box(AT[i] + RIGHT[i] * r, ALONG[i], RIGHT[i], 4.0, wide, low, high)
        mesh_object(ctx, f"{fork.name} {name}", v, f, colour=fork.name)

pads = {"speedup": 0, "weapon": 0}


def pad(kind, point):
    scene.make_pad_object(ctx, derive.pad_at(point, kind), kind, pads[kind])
    pads[kind] += 1


pad("speedup", ring[nearest(Vector((-1750, 450, 0)))])
# The branches are the longer ways: a pad in each of the two that are not always open.
for k, fork in enumerate(FORKS):
    if fork is not POINTS:
        branch = paths[3 * k + 1].points
        pad("speedup", branch[len(branch) // 2])
pad("speedup", paths[7].points[len(paths[7].points) // 3])
for x, y in ((-60, 0), (1300, 0), (-1300, 900)):
    pad("weapon", ring[nearest(Vector((x, y, 0)))])
assert bpy.ops.oag.add_pad_plates() == {"FINISHED"}

ground = [Vector((x, y, -8.0)) for x, y in ((-2600, -1100), (2600, -1100), (2600, 2000), (-2600, 2000))]
mesh_object(ctx, "ground", ground, [(0, 1, 2, 3)], colour="ground")

sc.oag_track_channels = ", ".join(
    MOD + name for name in ("points-main", "points-branch", "siding-open", "siding-shut", "yard-open", "yard-shut")
)
for channel, on, after, every in (
    ("points-branch", "leader_lap", 1, 2),
    ("points-main", "leader_lap", 2, 2),
    ("siding-open", "go", 20, 30),
    ("siding-shut", "go", 30, 30),
):
    row = sc.oag_sends.add()
    row.channel, row.on, row.after, row.every = MOD + channel, on, after, every

sc.world = bpy.data.worlds.new("World")
sc.oag_skybox = True
sc.oag_sky_gradient = True
sc.oag_sky_zenith = (0.04, 0.06, 0.16)
sc.oag_sky_horizon = (0.55, 0.38, 0.30)
sc.frame_set(1)
track = scene.write_track(ctx, os.path.join(out, "switchyard.track.toml"))
for warning in track.warnings:
    print("warning:", warning)
print(f"switchyard: {length:.0f} units a lap, {len(paths)} paths")
