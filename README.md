# OpenAntiGrav mod examples

Example mods for [OpenAntiGrav](https://github.com/topaxi/OpenAntiGrav). The
engine repository mounts this one as a submodule at `assets/mods/examples`, so the
game run from a checkout (`just play`) offers them, and its tests read them.

| Mod | What it shows |
| --- | --- |
| [`repainted/`](repainted/) (`oag.repainted`) | Repainted, the example of a **texture file** (`oag-textures.toml`): the Assegai's paint and a few banners of Pulse and HD, named as the disc names them, replaced by pictures `repainted/draw.py` draws. No module and no code. Off until turned on. |
| [`hillside/`](hillside/) (`oag.hillside`) | A track-only mod: one track of OpenAntiGrav's own format, with art. Raced from RACE REMIX's CUSTOM title, or from another mod's campaign. It also carries a WebAssembly **track module**, `hillside/ext/hillside_rain.wasm` (Rust source in `hillside/guest/`, `guest/build.sh`): the first craft of any kind to enter its final lap turns on Pulse's own rain, fades the sun's lens flare and greys the sky over 3 s. Runs only on this track, and only in a game built with the `extensions` feature; without it the track races dry. It says `simulation = false`: it only changes the picture, so the race is not MODDED. |
| [`hologram/`](hologram/) (`oag.hologram`) | A track whose wall and sign are drawn through the mod's own shader (`oag_shader`), no module. The track is the checkpoint circuit with two quads added by `hologram/hologram.py`. With the shader broken or the mod off, the plain materials draw. |
| [`moving-parts/`](moving-parts/) (`oag.moving-parts`) | Moving Parts, the example of **collision that moves**: a floor that slides over a gap in the road, a lift to a deck beside it, and a gate that shuts the road for two seconds. A track only, no module and no code, on every title. The engine's `scripts/blender/roundtrip.py moving` rebuilds it in Blender. |
| [`switchyard/`](switchyard/) (`oag.switchyard`) | Switchyard, the example of **gates that open and shut again**: three forks, one switched by lap, one by the race's clock (`[[channels.send]]`), one by a switch on the road (a trigger). Its track module shows a mod's code driving a gate: the switch does nothing for whoever is in the lead. On every title. `switchyard/switchyard.py` rebuilds the track in Blender; Rust source in `guest/`, the built module `ext/switchyard.wasm`. The module needs the `extensions` feature; without it the switch works for everybody. |
| [`example-campaign/`](example-campaign/) (`oag.example-campaign`) | NIGHT RUN, a custom campaign: disc circuits, a pilot of its own, a track it bundles (`tracks/practice-octagon.track.toml`) and Hillside out of `oag.hillside`. |
| [`grid-order/`](grid-order/) (`oag.grid-order`) | Grid Order, the example of `[tournament] grid`: no module and no code. A Tournament's second and later legs grid by the overall standing or by the previous leg's finishing order, picked on the mod's settings page, with your craft placed among the others instead of last. Off until turned on. |
| [`wall-penalty/`](wall-penalty/) (`oag.wall-penalty`) | Wall Penalty, a simulation mod in WebAssembly: a craft that touches a wall keeps a quarter of its thrust for 1.5 s. Rust source in `wall-penalty/guest/` (`guest/build.sh`), the built module committed as `wall-penalty/ext/wall_penalty.wasm`. Needs a game built with the `extensions` feature. |
| [`energy-turbo/`](energy-turbo/) (`oag.energy-turbo`) | Energy Turbo, a simulation mod in WebAssembly: a pickup of its own, handed out in place of every second Turbo and drawn as the Turbo on a red backdrop. Hold fire to boost on your shield, absorb it for half of what you spent, carry it over a speed pad to refill instead of boosting. Rust source in `energy-turbo/guest/`, the built module committed as `energy-turbo/ext/energy_turbo.wasm`. Needs the `extensions` feature. |
| [`gusts/`](gusts/) (`oag.gusts`) | Gusts, the example of **random numbers** in a simulation module: every two seconds each craft rolls (`chance`) for a headwind that takes 10 to 30 percent (`random_below`) of its thrust for a second. The host's per-module stream makes a replay and a rollback draw the same gusts. It also logs a line when a gust starts (`oag_ext::log`, debug builds or `OAG_MOD_LOG=1`). Off until turned on. Rust source in `gusts/guest/`, the built module `gusts/ext/gusts.wasm`. Needs the `extensions` feature. |
| [`milestones/`](milestones/) (`oag.milestones`) | Milestones, the example of the **lifecycle events** (`RaceStart`, `LapComplete`, `Finish`, `Destroyed`, `PutBack`): a two second banner on a person's HUD for each. The host delivers each at the first call after the race decided it, so a replay and a rollback show the banner on the same tick. Off until turned on. Rust source in `milestones/guest/`, the built module `milestones/ext/milestones.wasm`. Needs the `extensions` feature. |
| [`rival-cue/`](rival-cue/) (`oag.rival-cue`) | Rival cue, the example of the **craft pose** (`Craft::position`, `forward`, `velocity`): a line on a person's HUD saying whether the nearest craft is ahead or behind and whether the gap is closing, read off the body the simulation held at the end of the tick before, so a replay and a rollback show the same words. Squared distances and dot products only. Off until turned on. Rust source in `rival-cue/guest/`, the built module `rival-cue/ext/rival_cue.wasm`. Needs the `extensions` feature. |
| [`tether/`](tether/) (`oag.tether`) | Tether, the example of a mod's own **shaders**: a beam from your craft to the craft in your cone (`draw_beam`, `Aim::in_cone`), a ring on the road at each new lock (an effect drawn by a shader) and a darkened view while locked (a shader's screen fill), all in WGSL under `tether/fx/`. Drawn only, it does nothing to the race. Off until turned on. Rust source in `tether/guest/`, the built module `tether/ext/tether.wasm`. Needs the `extensions` feature. |
| [`window/`](window/) (`oag.window`) | Window, the example of a **secondary view**: a round window stands on the road ahead of your craft and shows the road further on (`portal_view`, `engine_texture`), with a procedural ripple for a view with no picture (`window/fx/window.wgsl`). Drawn only, it does nothing to the race. Off until turned on. Rust source in `window/guest/`, the built module `window/ext/window.wasm`. Needs the `extensions` feature. |
| [`checkpoint-circuit/`](checkpoint-circuit/) (`oag.checkpoint-circuit`) | Checkpoint Circuit, a track and its WebAssembly **track module**: the example of triggers, track properties, HUD text and the AI route hook. Each craft has 20 s to its next checkpoint gate (triggers with `mod_checkpoint = n`); past zero its energy drains until it reaches the gate or is wrecked. The pit lane beside the main straight is a real fork in the spline; inside it (the trigger `mod_pit = 1`) energy recharges, and an AI craft below 40 % energy takes it (`prefer-route`, found by the pit lane path's `mod_pit`). The clock and RECHARGING are the mod's own strings (`strings/english.toml`). Each gate's lamp band swells for a moment when a craft clears a gate: the track's `oag_on` animation starting on the mod's `oag.checkpoint-circuit/checkpoint` channel, the example of one. `checkpoint_circuit.py` rebuilds the track in Blender; Rust source in `guest/`, the built module `ext/checkpoint_circuit.wasm`. Needs the `extensions` feature; without it the track races as a plain loop. |

Writing a mod, with an agent or by hand: [`.claude/skills/oag-mod-author/SKILL.md`](.claude/skills/oag-mod-author/SKILL.md) is the guide (manifest, guest SDK, ABI rules, build loop, Blender).

![Hillside on Wipeout Pulse: the start gantry, the grid and the mountain range](hillside/screenshot.png)

*Hillside raced on Wipeout Pulse (PSP). The road, walls and sky are Pulse's own textures,
read from the player's disc at race time; the terrain, mountains, lake, gantry, grid and light
are this repository's. `hillside/hillside.py` rebuilds the track in Blender.*

### The mods running

Each frame is the mod in the running game on Wipeout Pulse (PSP), with only that mod on. The
road, craft and HUD are Pulse's own, drawn from the player's disc at race time.

![Milestones: the cyan GO banner at the top of the HUD as the race starts](milestones/screenshot.png)

*Milestones: the `GO` banner (cyan) a person's HUD shows for two seconds when the race starts.*

![Rival cue: FALLING BACK across the middle of the HUD with the field around the craft](rival-cue/screenshot.png)

*Rival cue: the line says whether the nearest craft is gaining or falling back (`FALLING BACK` here).*

![Tether: a dotted beam from the craft toward the craft ahead](tether/screenshot.png)

*Tether: the beam from your craft to the craft in its cone, drawn by the mod's own shader.*

![Checkpoint Circuit: the checkpoint clock counting down in the HUD, a gate on the road ahead](checkpoint-circuit/screenshot.png)

*Checkpoint Circuit: the mod's `CHECKPOINT` clock (seconds to the next gate) and the gate ahead.*

![NIGHT RUN's cell screen with its platinum target above gold and silver](example-campaign/screenshot.png)

*Example campaign: NIGHT RUN's cell screen, its own platinum tier drawn first among the targets.*

![Grid Order's settings page with the LATER LEGS BY row](grid-order/screenshot.png)

*Grid Order: the one setting the mod adds, on the MODS page's SETTINGS row. Its effect (a Tournament's later legs gridded by the standing) has no frame of its own.*

Gusts shows nothing of its own: it draws no HUD or effect, and the headwind is only a loss of speed.

Three more have no frame here: Wall Penalty's only visible part is a faint puff of dark smoke at the
nozzle, which looks the same as the game without the mod, so its effect is the thrust loss alone;
Window's view of the far road is not yet seen in a captured frame (the mod's fallback ripple
shows in its place); Energy Turbo's pickup, a red backdrop with its own icon, appears only after a
weapon pad hands out its Turbo, and no frame of it has been captured.

The tracks are for Wipeout Pulse only: their art borrows Pulse's textures by name. To
play them in an installed game, copy both folders into a mods directory. The
campaign needs `oag.hillside` installed beside it.

The formats are documented in the engine repository: the campaign in
`docs/formats/custom-campaign.md`, the track in `docs/formats/track-file.md`, mods
in `docs/tools/mods.md`.

## Rules

- **No game content.** Nothing extracted from a disc: a track borrows a disc's
  texture or sky by name, and the game reads it from the player's own disc. The one
  exception is a screenshot of a mod in the running game (maintainer, 2026-10-29), which
  shows the disc's art as it draws.
- `*.glb`, `*.blend` and `*.png` are stored with Git LFS (`git lfs install` once
  before cloning).
- Each mod folder has an owner; change only your own and `git pull --rebase`
  before pushing.

## Licence

MIT OR Apache-2.0, at your option ([`LICENSE-MIT`](LICENSE-MIT),
[`LICENSE-APACHE`](LICENSE-APACHE)).
