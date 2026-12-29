---
name: oag-circuit-author
description: Build, change or check an own circuit (a track file, *.track.toml plus .glb) for OpenAntiGrav from nothing, with the Blender oag_track add-on or with scripts. Use for the racing line and road, the start grid, turns and jumps, forks, walls, pads, magnetic floor, light, and the checks a finished circuit should pass.
---

# Authoring a circuit

This is a guide, not the spec. The engine repository owns the truth. Where this file and
the engine disagree, the engine wins. Paths that start with `docs/`, `crates/`, `schemas/`
or `scripts/` are in the engine repository.

Full reference: `docs/formats/track-file.md` (the format) and `docs/tools/blender.md`
(the add-on).

## What you make

- A circuit is two files in one folder: `name.track.toml` and the `.glb` it names.
- Your own PNGs stand in the same folder. Disc textures are named, never copied.
- `track.host` is the title whose disc the art borrows from. It is required when the
  art names a disc texture or sky. Racing it then needs that disc.
- A circuit that borrows nothing races on any title.
- `track.id` keys records and ghosts. Keep it once people have raced the circuit.
- Race it with `oag-game <disc> --race --track-file name.track.toml`.
- To list it in the menus (RACE REMIX, CUSTOM), put it in a track folder or in a mod's
  `tracks/`. See `docs/formats/track-file.md`, "How to race one".

Worked examples, in this repository:

| Folder | Shows |
| --- | --- |
| `hillside/` | one closed loop, art, sun and flare, built by `hillside.py` |
| `checkpoint-circuit/` | a fork (pit lane), triggers, built by `checkpoint_circuit.py` |

Both scripts run headless: `blender -b --factory-startup --python-exit-code 1 --python hillside.py -- tracks`.

## Order of work

Every change of the line moves everything that stands beside it. So work in this order.

1. Decide the host title (or none), the lap length and the lap time you want.
2. Lay only the line: spline, floor, walls, start. Drive it in all four classes. A file
   without art is complete and can be raced: the engine draws its collision, flat.
3. Add forks, jumps and pads. Drive again: every route, every class.
4. Add scenery and textures.
5. Add light data, and if you want them, trackside cameras and a visibility table.
6. Run the checks on the finished file.

## Sizes and the start

- On Pulse PSP the road is mostly about 40 units wide. A craft is about a quarter as
  long as that. The add-on's default half width is 20.
- The lap line is 154 units ahead of the start slot.
- With the add-on's **Add Start**, the lap line is spline point 0 (the curve's first
  control point). That holds for one closed curve. With a fork, place the start yourself,
  as `checkpoint_circuit.py` does (`derive.start_frame` of the full ring, turned so that
  the lap point comes first).
- The engine lays the grid from the start slot: 8 craft in two columns 20 apart, one
  craft every 19.8 units. The front craft stands about 15 units behind the line.
- So plan about 170 units of road before the line for the grid: straight, level, no pads.
- A start gantry is art, and its counting board is `[art.start_board]`: name one flat 4 by 1
  mesh, texture coordinates 0 to 1. In Blender, set the custom property `oag_start_board` on it. The
  host title's own card counts on it. Pure has no such card and draws nothing there.
- Check from the first and the last grid place that the board is seen whole. Over the lap line the
  front craft lost the top of one. A board 90 units past the line, its lower edge 12 up, was whole.
- Keep the road straight behind the line for the whole grid. On a bend some hosts can stand the
  last craft beside the road, where it falls.

## Turns, slopes and jumps: what the discs do

These are measurements, not rules. They come from 71 turns on 8 Pulse circuits, 102 on
12 HD layouts and 225 on 10 Wipeout 2048 layouts. A turn here changes heading by more
than 18 degrees.

Bank into the turn, in degrees. Each cell is "half of turns are at or under, nine
tenths are at or under".

| Turn radius | Pulse | HD | 2048 |
| --- | --- | --- | --- |
| under 90 | 21, 34 | 17, 33 | 1, 13 |
| 90 to 130 | 10, 20 | 9, 21 | 0, 16 |
| 130 to 180 | 7, 27 | 19, 35 | 8, 24 |
| 180 to 260 | 3, 19 | 4, 24 | 1, 21 |
| 260 to 400 | 6, 14 | 0, 14 | 0, 17 |

Fastest change of bank around the turn, degrees per 100 units, same reading.

| Turn radius | Pulse | HD | 2048 |
| --- | --- | --- | --- |
| under 90 | 30, 83 | 20, 32 | 5, 15 |
| 90 to 130 | 15, 32 | 15, 32 | 0, 16 |
| 130 to 180 | 18, 50 | 18, 27 | 10, 22 |
| 180 to 260 | 7, 23 | 10, 23 | 5, 20 |
| 260 to 400 | 8, 16 | 4, 11 | 2, 13 |

In S turns, the bank swing from one side to the other (half, nine tenths) is 15 and 35
degrees on Pulse, 16 and 39 on HD, 1 and 29 on 2048.

**Slopes.** On eight Pulse circuits, take the pitch that 95 % of each circuit's spline
stays under. It is 5 degrees on the flattest circuit and about 20 on the middle one.
Circuits with loops or vertical drops go far higher.

**Crests.** A faster class can leave a crest that a slower class drives over. Drive
every crest in Phantom.

**Jumps.** Measured with this engine's autopilot on three Pulse circuits (Arc Prime,
Tech de Ra, Fort Gale), all four classes:

- 0.6 to 1.6 seconds in the air.
- 17 to 36 degrees between the flight path and the floor at landing.
- The next bend starts 70 units or more after the landing. 70 is Phantom at Arc Prime.

**How to build a jump.** Leave the floor out for a stretch. The spline and the walls run
on across it. One small jump that a craft alone cleared in all four classes: a ramp 14 up over 200
units, 40 units without floor, then 300 units down. It gave 0.3 s in the air in Venom and 0.65 s in
Phantom. A second build of it gave 0.23 s in Venom and 0.17 to 0.35 s in Phantom.

- End the ramp exactly at the hole. A flat lip of 11 units before it made a slow craft fall in 11
  times.
- Race eight craft over it too. In Venom one to three opponents fell into the 40 unit hole on the
  first lap, over three races. With a 20 unit hole none did, but the jump was only 0.08 s.

**Leave room for a slow craft.** A craft that falls in is put back a short way before the
hole, and it comes slowly. The same jump with a 60 unit hole was fine at race speed, but
a craft that had once fallen in fell again 23 times. Make the hole short enough for well
under race speed. Look for a repeated jump in position at the hole in a long run.

## When a craft is put back

On Pulse's rules:

| Cause | Who | When |
| --- | --- | --- |
| in the air | all | 4 s with no floor under it |
| far from the line | all | over 200 units from its spline point for 0.5 s |
| a `reset` mesh | all | on touching it |
| stopped | opponents | under 1 unit/s for 2 s with throttle on |
| pinned | opponents | touching scenery and not 15 units away after 4 s |

- `track.air_seconds` (1 to 60) changes the air limit for your circuit. In Blender it is
  **Seconds in the air**. Set it for a jump longer than 4 s.
- Without it the host game decides. 2048's own events allow 8 s. HD and 2048 also use
  other distance numbers: `crates/title/src/recovery.rs`.
- A track file has no collision cage, so the cage never puts a craft back.
- The other rules: `crates/race/src/recovery.rs`, `docs/gameplay/leaving-the-track.md`.

**Roads over roads.** The chase camera rides above and behind the craft. Leave room for
both under an upper road. Then drive off the upper road and check where the craft ends.

## Magnetic floor

- A `mag_floor` mesh holds a craft to the road. It is what makes loops and inversions
  drivable (`docs/physics/README.md`).
- On eight Pulse circuits there are 15 mag floor stretches, on seven of the eight. They
  include loops, steep slopes, tight crests and banks up to 90 degrees. Three of the
  stretches have none of these.
- On the same eight circuits, 99 % of the road without mag floor is banked 35 degrees or less.

## Forks

- A fork is more than one spline path, joined by junctions.
- Each opponent flips a fair coin at a fork. So every branch must be drivable by the
  opponents in every class.
- The add-on panel has no junction controls. Set the scene property `oag_junctions`, a
  JSON list of `{"prev": [a, b], "next": [a, b]}` with `-1` for none.
- One fork needs three paths: 0 the main stretch beside the branch, 1 the branch, 2 the
  rest of the lap. `prev` and `next` hold path numbers, the main one first:

  ```json
  [{"prev": [0, 1], "next": [2, -1]}, {"prev": [2, -1], "next": [0, 1]}]
  ```

  Each path object carries `oag_entry` and `oag_exit`: the numbers of the junctions it
  starts and ends at. Here paths 0 and 1 have entry 1, exit 0. Path 2 has entry 0, exit 1.
- The paths are baked point meshes (`oag_track.scene.make_spline_object`), not curves.
  The first and last points of a branch are the same numbers, bit for bit, as those of the
  paths it meets.
- **Build Floor and Walls** cannot build a fork. Make its floor and walls yourself: widen
  the floor across both mouths, put no wall across them, and set a dividing wall only where
  the two roads are apart.
- Copy `checkpoint-circuit/checkpoint_circuit.py`.
- To compare branches, compare the **time** from split to rejoin in each class, not the
  length. Get it from the `--log-every` lines (see Checks).
- With `--autopilot`, `--seed` does not change the branch the player's craft takes, and
  one race may take a branch only once. Laps after the finish show too whether a branch
  can be driven. If a branch never gets driven, drive it yourself.
- The log does not say which branch an opponent takes.

## Walls and pads

- Put wall collision on both sides wherever a craft must not leave.
- Leave no gap where two walls meet, and no step into the road at a join.
- `--collision` draws the collision over the picture.
- A pad is a box on the road with a direction. It is what boosts or gives a weapon.
- A pad plate is only art. `oag_pad` marks it, `oag_pad_index` says which pad it shows.
- A speed pad just before a jump makes the jump longer. Check the jump with the pad and
  without it.
- Which pads each race mode arms: `[pads.<mode>]`, `docs/formats/track-file.md`,
  "Pads per race mode".

## Track parts that move

Keyframes on a floor or wall move its collision: a lift, a gate, a sliding floor. Examples:
`moving-parts/`, built by the engine's `scripts/blender/moving_parts.py`, and `switchyard/` for gates
that open and shut again and again, built by its own `switchyard.py`. A script sets the custom
properties `oag_loop`, `oag_on`, `oag_emit` and `oag_track_channels` (`docs/tools/blender.md`).

1. Tag the mesh `floor` or `wall`. Give it location or rotation keyframes.
2. Parent its picture to it.
3. On the keyframed object set **Motion**: `loop`, or `clamp` to stay at the last key.
4. To start it on a trigger, use one channel name, `<mod id>/<name>`, in three places: **Emit** on
   the trigger (an Empty `oag/triggers/<name>`), **Channels published** on the scene, **Start on** on
   the keyframed object. **Start on value** is optional: only that value starts it. Miss one of the
   three and the gate stays shut; the load report says so.
5. A floor takes a craft along (`oag_carries`). Turn that off to let it slide away under one.
6. **Caught by a moving part** (`track.trapped`) is `put_back` or `destroyed`. In Time Trial and
   Speed Lap a caught craft is always put back.

How it runs:

- Without **Start on** a part moves from the first tick. With it, it starts when a craft enters the
  trigger. A start while it moves is ignored. One that ends elsewhere than it began plays once.
- A moving wall pushes a craft and costs shield.
- Opponents wait at a shut gate, or take an open branch if they are still 330 units before the
  fork. Put a gate's trigger well before the gate. A gate with an **Off** order opens by itself for
  whoever waits (below); at any other they stand for 20 seconds and are then put back.
- Opponents do not ride lifts. Keep their line off one.
- A lift that stops dead at 30 units a second throws a craft about 10 units up. Slow it down
  before the top.

### A gate that opens and shuts again

1. Set Motion to `clamp`. The keys say one way only: open at the first key, shut at the last, or the
   reverse.
2. `oag_on` plays the keys forwards, `oag_off` backwards. Two channels, or one channel with
   `oag_on_value` and `oag_off_value`. An order in the middle of a movement turns the gate round where
   it is. If both come in one tick, `oag_on` wins.
3. **Where it takes the road, let it stand still for 3.5 seconds after the order.** That is the time
   the fastest craft needs to stop or be through; the loader warns below it. Behind a fork take 5: a
   craft may have chosen its way already. Put the still time at the open end of the keys, so that the
   gate opens at once.
4. `oag_gives_way`: the seconds after which it opens by itself for a craft that waits, 1 to 600.
   15 when absent, 0 for never. Leave it on unless the race may truly stand still.
5. Show which way is open where a player still can choose: a board over each way, 1.6 seconds of
   driving before the fork, with a cross or an arrow and not the colour alone. To turn it with the
   gate, give it and **each of its children** the gate's `oag_anim` name and the same `oag_loop`,
   `oag_on`, `oag_off` and `oag_gives_way`. A child without them plays by itself in a loop.
   `switchyard/switchyard.py` does it.

Who gives the order:

| Order | How |
| --- | --- |
| a place on the road | a trigger with **Emit** |
| a lap | `[[channels.send]]`, `on = "leader_lap"` (once for the race) or `"craft_lap"` (each craft) |
| the race's clock | `[[channels.send]]`, `on = "go"`, `after` in seconds from GO |
| anything else about the race | a module: `reply.emit` (skill `oag-mod-author`) |

```toml
[[channels.send]]
channel = "my.track/shut"   # listed in [channels] publishes
on = "leader_lap"
after = 2                   # when 2 laps are done; with "go", seconds
every = 2                   # and every 2 after that; leave out for once
values = [1, 2, 3]          # optional: one is drawn each time, the same on every machine
```

In Blender: the panel's **Sent by lap and by the clock**. At most 16 rows. A lap cannot open the only
road, because nobody completes one while it is shut: use the clock or a trigger there. An engine older
than 0.6 ignores the rows without a word.

The export and the reader refuse, by name:

- a moving mag floor, reset surface, cage, pad, trigger, start or spline;
- a point faster than 120 units a second, or an animation longer than 120 seconds;
- a `loop` that ends elsewhere than it began;
- `STEP` keys, an animated size, two animations on one collider;
- more than 64 moving colliders, or **Start on value** without **Start on**.

## Light

How it works:

- Each spline point has a light scale, 0 to 255. It sets how bright a craft is there. A branch
  has its own: give it the same values as the main path where the two share road.
  255 is full. Pulse and Pure on PSP hosts use it.
- In Blender, a spline's **Cover light** below 255 lowers it wherever art is overhead.
- `COLOR_0` is the baked light on the art. It does not set the light on the craft.
- `[art.sun]` and `[art.ambient]` light the craft, on the same hosts, and give the sun
  its direction.
- Particle effects (`[[art.effect]]`) may start at most one burst in any second. All effects of
  the file count together, and those with bursts share one `every`. A file
  that asks for more is refused. More than three flashes a second can hurt a player.

## In Blender

1. Install: zip `scripts/blender/oag_track`, then Preferences, Get Extensions, Install
   from Disk. Blender 4.2 or later. The panel is in the sidebar (N), tab **OAG**.
2. Draw a closed Curve and tag it `spline`.
3. **Build Floor and Walls**, then edit or replace the meshes.
4. **Add Start**.
5. Add pads at the 3D cursor. **Place Pad Plates** if you want the plates as art.
6. Set the track id, title, **Runs on** and **Offered on**.
7. **Export OAG Track**.

- Only tagged objects become collision and markers. An untagged mesh that renders is art.
- The racing line for opponents is computed from a Curve spline. **Compute Racing Line**
  makes a curve you can edit.
- Axes: Blender `(x, y, z)` is format `(x, -z, y)`.

## Another disc of the same title

A circuit made with Pulse's PSP disc also races on the PS2 disc, which lacks some pictures. The
engine looks in the named circuit first, then in the `also` places of that texture in their order,
then for the same picture elsewhere on the disc. What it does not find draws nothing, and the load
report names it. `just suggest-host-textures TRACK IMAGE OTHER OUT` (engine source) lists the nearest
pictures of the other disc with a sheet to choose from. An engine older than `also` refuses the file.

```toml
[[art.texture]]
host = { entry = "...", name = "...", also = [{ entry = "...", name = "..." }] }
```

An `also` row names the picture to draw on a disc that lacks the first one. `hillside/` and
`checkpoint-circuit/` have some; a script sets them as the image's `oag_host_also`.

## From scripts

- `hillside.py` and `checkpoint_circuit.py` import the add-on and build a scene headless.
  `OAG_ADDON_DIR` points at the folder that holds `oag_track`.
- The add-on does not author banking or a width per point.
- For a banked line, a script writes the spline as a baked point mesh with its own
  lateral and down vectors: `oag_track.scene.make_spline_object`. Export writes baked
  records as they are, so the script must also set the racing line.

## Track file keys

One line each. The full meaning is in `docs/formats/track-file.md`, the schema is
`schemas/v1/track.tosd`.

| Key | For |
| --- | --- |
| `[toml-schema]` | kind and version of the file |
| `[track]` `id`, `title`, `glb` | identity and the geometry file |
| `[track]` `host`, `titles` | the disc the art borrows from, and who is offered the circuit |
| `[track]` `air_seconds` | time in the air before a put-back |
| `[track]` `trapped` | what happens to a craft a moving part catches |
| `[spline]`, `[[spline.path]]`, `[[spline.junction]]`, `[counts]` | checked against the glb |
| `[art]`, `[art.sun]`, `[art.skybox]`, `[art.lensflare]`, `[[art.light]]`, `[[art.texture]]` | sky, light and textures |
| `[[art.camera]]`, `[art.screen]` | trackside cameras, and a mesh that shows the race |
| `[art.start_board]` | the mesh that counts down at the start |
| `[[art.effect]]` | a particle effect of the host title |
| `[[art.section]]` | what can be seen from where, for a heavy circuit |
| `[pads.<mode>]` | which pads a race mode arms |
| `[props]`, `[channels]` | values and events for mods |
| `[[channels.send]]` | what is sent by lap and by the race's clock |
| `[loading]`, `[preview]` | own loading screen and menu pictures |

Art meshes take settings as glb node extras: `oag_blend`, `oag_glow`, `oag_shine`,
`oag_scroll`, `oag_water`, `oag_section`, `oag_shader` and more. See the node table in
`docs/formats/track-file.md`, "Glb".

## Checks before you call it done

Run these on the finished files.

1. **Load report.** The report is logged at debug level.

   ```sh
   RUST_LOG=warn,oag=debug oag-game <disc> --race --track-file x.track.toml --dry-run
   ```

   The report is long. Read from the line `track file "..."` on. Every track file warns
   `<Collision>: absent`; that is expected.

2. **A craft alone, every class** (`venom`, `flash`, `rapier`, `phantom`).

   ```sh
   oag-game <disc> --race --track-file x.track.toml --autopilot --mode time_trial \
     --class phantom --ticks 12000 --log-every 1 --screenshot out.png > run.log
   ```

   - `--ticks` counts at 60 a second. Give enough for the countdown and the whole race.
     The run goes on after the finish, with a slower craft: take lap times from the race's
     own laps only.
   - `at [x, y, z]` is in the format's axes. `grounded 0.0` means the craft flies: count
     those lines for the time in the air. (`in the air` counts weapons.) The line names no
     lap and no path; tell them apart by position.
   - Each put-back is one line at debug level: `put back: craft N, cause, at [x, y, z]`.
     Set `RUST_LOG=warn,oag=debug` and add `2>&1` after `> run.log`. Craft 0 is yours. The
     place is where it was put, not where it fell. The causes: `airborne`, `distance`, `reset`,
     `stalled`, `caught` (a moving part), `wrecked`, and `beneath` and `cage`. A fall into a hole
     mostly reads `distance`.
   - `--trace-out` does not fly the autopilot. Use `--log-every` with `--screenshot`.

3. **Eight craft, every class, several seeds.** The same command with
   `--mode single_race --seed N`. The log lines follow only your craft. For opponents,
   look for `put back: craft N`. Watch a race too.
4. **Places of interest.** Add `--collision`. `--pose X,Y,Z,YAW` starts the craft at a
   chosen spot: position in the format's axes, `YAW` in degrees, 0 along the track.
5. **Gaps, pads and loops** (needs the engine source).

   ```sh
   cargo run -p oag-trackfile --example track_gaps -- x.track.toml
   cargo run -p oag-trackfile --example track_loops -- x.track.toml
   ```

6. **Visibility table**, if you have one. Take the same shot with `--pvs true` and
   `--pvs false`. The pictures must match.
7. **Every mode you offer:** every fork route, every class, time trial, single race,
   `--mode zone`, split screen (`--players 2`).
8. **Another machine.** Copy only the circuit's folder. Nothing may be needed outside
   it, apart from the host disc.
9. **Drive it yourself.** The autopilot shows that a line can be driven, not how it
   feels.

## Known gaps

- The add-on has no banking and no width per point.
- The add-on's panel has no controls for `oag_start_board`, `oag_glow`, `oag_shine`, `oag_water`, `oag_scroll`,
  `oag_section`, cameras, screen, effects or sections: they are custom properties. Import and
  export keep them. The table is in the engine's `docs/tools/blender.md`, "Cameras, a screen,
  effects and sections".
- `oag_culled` is stored but not applied to a track file's art in a race: both sides of
  a surface are drawn.
- HD, 2048 and Omega: art is not exported from their circuits, and racing a track file
  with them as host is little tested.
