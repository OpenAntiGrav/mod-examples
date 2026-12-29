---
name: oag-mod-author
description: Write, change or debug an OpenAntiGrav mod - an oag-mod.toml, a WebAssembly simulation extension (rules module or track module) on the oag-ext guest SDK, a particle effect, HUD text or icon, a string file, a custom track (Blender oag_track add-on) or a custom campaign. Use for anything in this mod-examples repository or any mod built against the OpenAntiGrav engine.
---

# Authoring an OpenAntiGrav mod

This is a guide, not the spec. The engine repository owns the truth (paths at the
end); when this file and the engine disagree, the engine wins and this file is stale.
State checked against engine branch `wasm-extensions`, ABI 1 revision 8, 2026-12-14.

## Layout of this repository

One folder per mod, each with `oag-mod.toml` at its root. Examples to copy:

| Mod | Kind | Copy it for |
| --- | --- | --- |
| `wall-penalty/` | rules module | smallest complete guest: one event, one command, one effect |
| `energy-turbo/` | rules module | a pickup of its own, HUD outputs, strings, effects, state in a blob |
| `hillside/` | track + track module | a track in Blender (`hillside.py`) and a module bound to that track |
| `hologram/` | track + shader | a wall and a sign drawn through the mod's shader (`oag_shader`), no module |
| `moving-parts/` | track | floors and walls that move: a sliding floor, a lift, a gate |
| `example-campaign/` | campaign | a campaign, a pilot, a bundled track, another mod's track |

## The manifest, `oag-mod.toml`

Starts with `toml-schema = { location = "https://openantigrav.pages.dev/mods/schemas/v1/mod.tosd", version = "1.0.0" }`.
`[mod]`: `id` (lowercase letters, digits, `.`, `-`, `_`), `name`, `version` (semver),
`authors`, `license` (SPDX) or `license-file`, `description`, optional `repository`,
`homepage`, `keywords`, `titles` (a mod whose `titles` leave out the running title is not loaded or offered on it; a texture pack's are filled from its `[games]` serials when absent; slugs: `wipeout-pulse`, `wipeout-pure`, `wipeout-hd`,
`wipeout-omega-collection`, `wipeout-2048`; empty means any), `needs-titles` (slugs of titles whose
disc the mod draws from: it loads without one and the MODS page says which is missing; a build that reads only one disc, the web page, does not offer a mod needing another title's), `needs-title-count` (2 or more: how many titles' discs the mod needs to be of any use, without naming them, `remix` says 2; only the one-disc web page acts on it, by not offering the mod), `oag`
(semver requirement),
`default-enabled` (bool, default `true`; `false` ships the mod off until the player turns it on
on the MODS page, stored as `[mods] enabled = [id]` in the settings file),
`network-races` (bool, default `true`; `false` keeps the mod's `fallback/` entries and
`[weapon-stats]` and `[ai-aim]` out of LAN and online races, which then never list the mod, see below).
No licence still loads but is flagged. A LAN host sends a race mod to a joiner who lacks it only under an SPDX `license` that lets a copy be handed on (MIT, Apache-2.0, BSD, Zlib, CC...; not GPL, MPL, a `license-file` or none); it packs the folder without `guest/`, `target/`, `node_modules/` and dot-files (a file the manifest names always travels), and refuses a folder holding a symlink (engine ADR-0118). Check one with `just mods-check <path>`
(engine checkout); `just mods-list` shows what the search finds.

| Table | Purpose |
| --- | --- |
| `[extension]` | `simulation` (required with a module: `true` for a module that may change the race; `false`, a track module's alone, for one that only changes the picture, see below), `api = 1`, `memory_pages` (1 to 256, default 16; 2 holds the SDK with a 16 KiB stack), `state_bytes` (optional: leave it out and the module's own `oag_state_len`, which `export!` writes from the `blob!`, is the length; if you write one it must equal it; at most 1,024), `drives_ai_pickup` (bool, default `false`: the engine raises `pickup-fire` for an AI craft holding your pickup wherever it would fire a Turbo; `true` raises nothing for the AI and the module decides from the observation, then `clear_pickup`s) |
| `[extension.rules]` | `module = "ext/x.wasm"`: runs in every race the mod is on for, every craft, AI too |
| `[extension.track]` | `module = ...` and `track = "tracks/x.track.toml"`: runs only in a race of that track file, never a disc circuit. With `simulation = false` it is picture-only: the engine refuses any other command (below), and the race is not MODDED, keeps its ghost and is recorded without the module |
| `[weapon-stats.<table>.<weapon>]` | Set attributes of the weapon tables of your `titles`, no code and none of the disc's file: `[weapon-stats.elimination.leachbeam]` then `damage = 0.2`. `<table>` is `race` (`WeaponStats_Race.xml`) or `elimination` (Eliminator's); `<weapon>` the lowercase names `[pickup]` uses (`rocket` ... `leachbeam`, `repulser`, `shield`); each key an attribute of that weapon's `<Stats>` in the file's own spelling (`active_time`, `slowShipFactor`, `time`; `rate` is rounds per second) and each value a number. Only attributes the engine decodes; an unknown table, weapon or attribute refuses the mod at load, naming it and listing what is known. It replaces what the disc authors and never adds: an attribute or weapon the table lacks is skipped (the load report says so). The first mod in search order wins an attribute. Applies to every race of that table, the original campaign included (medal targets unchanged), and, unless `network-races = false`, makes the mod one a LAN or player-hosted race lists, its values part of its content hash. Worked example: `oag.rebalance` in `OpenAntiGrav/official-mods` |
| `[ai-aim.<weapon>]` | Set how the engine's own AI driver lines up a straight shot, no code: `[ai-aim.rocket]` then `pull = 0.5`. `<weapon>` is `rocket`, `plasma` or `cannon` (others refused by name); keys `pull` (0 to 1, how far the lean goes toward the rival; 0 is off), `min-range`, `max-range` (units), `lead` (0 to 1, share of the rival's drift predicted), `max-flight` (s), `lead-miss` (units), `patience` (s held waiting for a led shot), `lean-after` (s), `let-go` (s); each a finite number not below zero, a whole number allowed. They replace the defaults as the base every difficulty degrades from (Elite, the default, and Ace fly them as set; Skilled and Novice scale `pull`, `lead`, `patience` and `lead-miss`: a share of the first three, a wider `lead-miss`); the original's AI never reads them. First mod in search order wins a value. Like `[weapon-stats]`, a race mod: in its content hash, and applied in LAN and online races unless `network-races = false`. Engine doc: `docs/tools/mods.md`, "AI aim" |
| `[tournament]` | `grid = "mod.<your id>.<key>"`: a setting of your own whose pick orders the grids of a Tournament's second and later legs, with no code. Give it a `choice` row (`values = ["overall standing", "previous leg"]`, a `default`) on your settings page. `overall standing` is total points so far, `previous leg` the finishing order of the leg before; both place the player's craft too (the title's own rule starts the player last). Any other value, or another mod's setting (refused at load), leaves the title's rule; the first mod in search order that is on wins. It changes only the single-player Tournament (campaign events), never a LAN or online race, and a replay keeps the grid itself. Worked example: `grid-order/` here |
| `[channels]` | `publishes = ["<mod id>/<name>"]`, `listens = [...]`: the event channels the mod's modules send on and hear (see below). Names are `<mod id>/<name>` (lowercase letters, digits, `-`, `_`; the id may also have `.`); a published one starts with this mod's own id. Malformed, repeated or foreign-namespace names refuse the mod at load, by name. The MODS page shows SENDS and HEARS, and **NO ONE SENDS** when a listened channel is sent by no mod (or track file) that is on |
| `[effects]` | `name = "fx/name.toml"`: parametric particle effects. A guest fires one by its key (`reply.fire_mod_effect(&craft, "sputter")`); a key the manifest lacks faults the module, naming it. `name = { file = "fx/name.toml", as = ... }` instead plays the effect on a disc trigger in place of the disc's, no module needed: see "Effects that take over a trigger" |
| `[shaders]` | `name = "fx/name.wgsl"` (`.wgsl` or `.wesl`): your own fragment shaders, see "Shaders". A guest names one by its key (`reply.screen_fill_shaded(&craft, rgba, "wormhole")`), an effect's `shader` key the same; a key the manifest lacks faults the module, naming it |
| `[sounds]` | `name = "sounds/name.wav"`: your own sounds, 16-bit PCM WAV (mono or stereo, any rate, at most 4 MiB), never a game's audio. A guest plays one with `play_mod_sound` by its key; a file that fails to decode plays nothing and the load report names it |
| `[icons]` | `name = "path.png"` or `"path.svg"`: icons for `hud_mod_icon` and `[pickup]` (missing or unreadable draws nothing, load report names the file and the error). An **SVG** is rasterised at load, off the render thread, at the exact pixel size the pickup slot has on screen, and again (still off the render thread) when the window size or Safe Area changes, so a hard edge stays one texel wide at every size; `hud_mod_icon` draws it at that slot size where the HUD has a pickup slot, else at its declared size; its `width`/`height` (or viewBox) set the aspect and, on Pure, the size in layout units. No `<text>` (a text node draws nothing: convert it to paths) and no `<image>` (never read). A PNG is drawn as authored and scaled, so pixel art stays a PNG. See `energy-turbo/icons/energy.svg` |
| `[campaign-medals]` | The art Pulse's Cell Selection fills a medal hexagon with, in place of the colour swatch (Grid Selection's tier hexagons keep the swatch): `source = { title = "wipeout-hd" }` (that title's own disc ships the atlas, read at run time; swatches stay without the disc) or `{ mod = "<key of [icons]>" }` (your own PNG, cut into equal rows: `tiers` rows per block, three blocks easy/medium/hard from the top when `per-difficulty`; drawn on the campaigns your mod carries only, `example-campaign/ui/medals.png`); `per-difficulty = true` (a block of three tiers per difficulty, a cell draws the block of the difficulty its medal was earned on, the middle block when none is saved, the rule HD's Cell Selection uses); `tiers = ["gold", "silver", "bronze"]` names the tier of each atlas row of a `mod` atlas, top to bottom, by the names a campaign's tiers carry (`gold`, `silver`, `bronze` or a `[[medal-tier]]` of its own, each once; a campaign tier no row names draws its colour as a swatch). Pair it with `[mod] needs-titles = ["wipeout-hd"]` so the MODS page says which disc is missing. A frame is scaled to the hexagon's rect (flat-topped). See `official/hd-medals` |
| `[texture-pack]` | `format = "ppsspp"` or `"pcsx2"`, optional `ini` (PPSSPP, default `textures.ini`), `folder` (PCSX2, required: the `textures/<serial>/replacements` folder) and `serials`: the mod is a texture pack drawn in place of the disc's textures, on the source of its emulator's platform only (PPSSPP's on a PSP, PCSX2's on a PS2; Pulse PS2 and PSP are one title, and the pack is not offered or drawn on the other, whatever its `titles`). It starts **off** (`[mod] default-enabled`, absent means false here and true for every other mod). A folder or zip with a `textures.ini` at its root (PPSSPP) or a `textures/<serial>/replacements` folder (PCSX2) and no `oag-mod.toml` is recognised without one; `oag-mod init-pack <folder>` writes that manifest out |
| `[pickup]` | **Required** of a mod that sends `give_pickup` or `pickup_roll`: `icon = { title = "turbo" }` or `{ mod = "<key of [icons]>" }`, and `colour = { rgba = "RRGGBBAA" }` or `{ title = "shield" }`. `title` is a lowercase weapon (`rocket` ... `disruptor`, `leachbeam`, `repulser`). Exactly one key per side; a bad weapon, a `mod` outside `[icons]` or a bad `rgba` refuses the mod at load, by name. Without the table the module is faulted for the race on its first `give_pickup`/`pickup_roll`, naming it. Optional `[pickup.titles.<title>]` tables (title = a lowercased hyphenated title name such as `wipeout-hd`) give `icon` and/or `colour` for one title over the base look: ship one icon per title. The icon is scaled (aspect kept) to the box the title's own Turbo glyph fills and centred on it, measured from its drawn pixels, so a transparent margin never shrinks it; Pure draws its striped backdrop and then the PNG at its own size (shrunk to fit), centred on the backdrop: ship the glyph alone, about 55x28. Optional `[[pickup.odds]]` rows inside it, `{ title?, class?, ai, human, front, back }` (weights finite, at least 0), make the **weapon pads** hand the pickup out beside the title's weapons at the most specific matching row (title and class, title, class, neither; `class` is a pickup table's class, any case, so 2048's per-class tables each take a row). That module then owns the mod pickup from the race start; a second mod's rows are left out; a fault ends the odds |

Other files: `strings/<language>.toml` (`[strings]` rows `ID = { text = "...", human = false }`;
`human = true` only when a person wrote or approved it; ship `english.toml`, it is the
fallback), `menu.toml` (menu rows, closed set of existing pages and actions; a `[[page]]` with `[[page.entry]]` rows of the shipped menu's grammar adds a page of your own, tree id `<mod id>/<id>`, named by its short `id` in a `target` of your own rows; it must be reached by one of your rows, or the mod is refused naming the page; a mod's options go on a settings page, not the main menu: a top-level `settings = "<page id>"` names one of your pages, the SETTINGS row of your mod's detail page (MODS lists the mods; accept on yours opens it) opens it while your mod is on, and no row of yours needs to reach it (a `settings` naming no page of yours refuses the mod); a `choice` row's list may be a query table, `values_from = { query = "tracks_of", of = "<setting key>" }` (queries: `titles_available`, `tracks_of`, `teams_of`, `variants_of`, `speed_classes_union`, `ai_difficulties`, `custom_tracks`, `modes_of`; `of` must be a choice row's `setting` on your own pages, empty means the booted title); `tracks_of`/`teams_of`/`variants_of` with an `of` list the title the `of` row's value names (use a `titles_available` or `craft_titles` row) and re-list when it changes; each takes one companion setting, also a choice row on your pages, that re-lists it too: `tracks_of` `craft_title = "<key>"` (custom tracks under CUSTOM checked against that craft title), `teams_of` `class = "<key>"` (only the teams authoring that class; when a `launch_race` row of yours reads the same key, the class that race runs narrows instead, so Venom while its `mode` is Zone or Detonator, and a mode change re-lists), `variants_of` `team = "<key>"` (that team's variants), `modes_of` `track_title = "<key>"` (with `of` the craft title row: the race modes that craft can launch on that circuit title, so a MODE row on a `launch_race` page never offers one the load refuses); a choice row may carry `default = "<value>"`, what it holds until your mod has saved a pick; a pick its list no longer offers is saved as the value the row shows, and dependent rows re-list down the chain; RACE REMIX in `OpenAntiGrav/official-mods` (`remix/menu.toml`) is the worked example of a two-title page; an `action = "launch_race"` row on such a page with `launch = { track_title = "mod.<id>.<key>", track = ..., craft_title, team, variant, mode, class, difficulty }` races the sources those settings name (a key is an engine setting like `race.mode` or `race.class`, or a `mod.<id>.<key>` of your own; a key left out is the booted title's; a `launch` on any other action, or an unknown input, refuses the mod; `[[entry]]` rows cannot carry `launch` yet); a row's `setting` on your page must be `mod.<your id>.<key>`, or the mod is refused; a value in `values` that is one of the engine's own words (`on`, `off`, `low`, `medium`, `high` and the rest of `WORDS` in the engine's `crates/ui/src/menu/value_words.rs`) is shown in the player's language, the stored value staying as you spelled it; any other value is shown as spelled, in every language; a `choice` row may carry `disabled_by = { setting, value | values }` (greyed while it holds) or `pinned = [{ setting, value | values, shows = "<option>" }]` (greyed and showing that option, the stored pick untouched); a pin may instead say `label = "TEXT"` with `string_id` (your or the engine's translated words) and `disc_string_id` (the booted title's own word) for text the list does not hold, never both `shows` and `label`; `item_page` (the engine's key for its MODS list, seen in the shipped menu) is not for a mod page and refuses the mod),
`campaigns/*.toml`, `pilots/*.toml`, `tracks/*.track.toml` + `.glb`, and
`fallback/<title slug>/...`: asset files named by their path under that folder
(`fallback/wipeout-pulse/Data/XML/Foo.xml` is Pulse's `Data\XML\Foo.xml`), answering only a
name no disc or DLC holds (after the DLC, before the engine's own fallback; a player's
`overrides/<title>/` still wins; the first mod in load order wins between mods; a title the
manifest's `titles` leaves out is ignored). It cannot replace disc data. Load order is
the search order (texture packs newest dated first) until the player moves a mod with the ORDER
row of its MODS detail page; one order decides every conflict between mods, and a network race
ignores it (id order). A mode that loads data
of its own (Detonator) is offered on a title only where all of it resolves, so such a mod can
turn a mode on: `oag.detonator-pulse` in `OpenAntiGrav/official-mods` is the worked example.
**Network races** (engine ADR-0103): a mod with fallback entries, `[weapon-stats]`, `[ai-aim]`, a track, a
campaign or a simulation module is a **race mod** unless `[mod] network-races = false` (absent:
true; then no LAN or online race lists or mounts it). A LAN or player-hosted room lists the race
mods its host has on, and a joiner needs each one **file for file** (engine ADR-0119): a SHA-256 over
every file a package of the mod holds, the manifest included, so a folder, a `.zip` and an `.oagmod`
of one release are the same mod and a changed string, icon or version is **another version**.
`guest/`, `target/`, `node_modules/` and dot-files do not count (unless the manifest names a file
there); other stray files (`Thumbs.db`) do, and so does a checkout that rewrites line endings.
Installed on or off is enough, and the race mounts the host's set. A LAN host can send its copy to a
joiner for that one race, held in memory only. A replay compares less: the modules, `fallback/`,
`tracks/`, `campaigns/`, `[weapon-stats]` and `[ai-aim]`. A server room
(`oag-server lobby --mods DIR`, engine ADR-0120) races the race mods its creator has on, each
only when the server's folder holds the identical mod (`default-enabled` there does not matter),
but **runs no mod code**: a mod with an `[extension]` is left out of
it, so keep what a server should race in a data-only mod. Bump `version` with every release. A mod with a
module needs an engine built with the `extensions` feature; the web page and iOS have none, and
list a mod that is only a module (no tracks, campaigns or fallback entries) dimmed, as unavailable. No module runs in an
original campaign or an online race; a **LAN race runs the host's modules on every machine** (engine ADR-0121), the host's `sim` picks included, and replays up to 30 ticks whenever a guess was wrong. So keep every bit of state in the state blob: guest memory and globals are new each tick, and a module that counts on them plays wrong everywhere. Do not recurse deeply (a stack overflow can come at another depth on another processor), and keep the `.wasm` under 1 MiB (a larger one is refused unread). A race running one is MODDED: it records its inputs and the replay header names the module by id, version and SHA-256 (a replay or a screenshot of the race is rebuilt only with that exact build of the module), and it sets no ghost.

**Picture-only track modules** (`simulation = false`, `hillside/`). The engine holds the module to commands that only change what is seen: `fire-effect`, `fire-mod-effect` (also `-at`), `stop-mod-effect`, `screen-fill`, `fov-offset`, `draw-beam`, `set-shader-param`, `portal-view`, every `hud-*`, `raise-warning`, `pickup-look`, `set-weather`, `set-sun` and `grade-sky`. Any other command, sounds (`play-cue`, `play-mod-sound`) and `emit` included, faults the module and none of that tick's reply lands. Its manifest has no `[pickup]` or `drives_ai_pickup`. Its state blob is kept and rolled back but not hashed.

## A custom campaign, `campaigns/<id>.toml`

The engine's `docs/formats/custom-campaign.md` is the spec; `example-campaign/` is the worked file. Beyond
`[campaign]`, `[[grid]]` and `[[grid.event]]`, a campaign sets **its difficulty once**, in `[campaign]`:

```toml
[campaign]
difficulty = "medium"   # easy | medium | hard (the original driver), or novice | skilled | elite | ace (ours)
progression = "ramp"    # flat (default: every cell at the base) | ramp (first cell at the base, last at the top)
```

- It is the base for every event that names no `difficulty` in its own `[grid.event.field]`; an event that does
  keeps its own. An event with no `[field]` follows it too. With neither key set, the player's screen rung applies as before.
- An event takes the rung of the driver it flies; a word from the other ladder keeps its relative place
  (`easy` = `novice`, `medium` = `skilled`, `hard` = `ace`).
- "Later" is the tier's position in the file, then the event's position within the tier, every event counting.
  A ramp with no `difficulty` starts at the bottom. There is no per-tier step in v1.0.
- **Medal tiers.** A campaign may declare its own medals, best first, in `[[medal-tier]]` (`name`, `points`,
  `colour = "#RRGGBB"`, optional `string_id` for the tier's word from the mod's `strings/<language>.toml`: the active language over `english.toml`); without the list it
  is the title's gold 3, silver 2, bronze 1. Targets keep the `gold`/`silver`/`bronze` keys and name any other tier in
  `extra = [{ tier = "platinum", target = 70.0 }]` (in `medals` and in each rung); `requires` takes `medal = "<tier>"`,
  and a better tier counts as the lesser one it beats. Records store the tier by name, so renaming a tier forgets it.
  Tiers beyond gold, silver and bronze show their colour and word and stand in for the nearest standard tier below them
  for the trophy and jingle. See `example-campaign` (platinum above gold).
- **Medal-count unlocks.** `unlock = { earned = { medal = "gold", count = 10 } }` opens an event once that many events
  of the campaign hold at least that medal (`medal` defaults to `gold`, `any` is allowed). It adds to `requires`
  (both must hold) and cannot be combined with `open`.
- **Gate, then neighbours.** `neighbours = true` beside `requires` or `earned` keeps the event locked until they hold,
  then opens it by the title's neighbour rule rather than at once. Gate a tier's start event alone and give every other
  event the gate plus `neighbours`, so paths open from the start hex.
- **Platforms.** `[campaign] platforms = ["psp"]` offers the campaign only on those consoles' sources (`psp`, `ps2`,
  `ps3`, `vita`, `ps4`); `titles` cannot tell Pulse's PSP and PS2 releases apart.
- **Another disc's circuit** (`track = "wipeout-pure:Karbonis"`): any circuit that disc declares, `Classic` and `Zone`
  ones included. A tournament names all its legs on one disc. Its weapons, their effects and sounds are the craft's
  title's (the booted one), so `[weapon-stats]` and `[ai-aim]` are matched against that title, not the circuit's.
- **Eliminator rules.** An `elimination` event may set `rules = "native"` (default: the title's own, kills) or
  `rules = "fury"` (HD/Fury's Eliminator on a title that plays it, today Pulse: points, the L1 half turn, a field strip
  down the left of the HUD). Under `fury` the medal targets are points, and the race ends when a craft reaches the gold
  target (200 with no gold). `rules` on another mode refuses the campaign by name; `fury` on a title without it refuses
  the event when it is confirmed.
  The in-game editor writes it from its `ELIMINATOR FURY` mode (an `elimination` event, no medals: its targets would be points).
- The in-game editor (Pulse: RACE CAMPAIGN, NEW CAMPAIGN) writes the same two keys from its campaign page, and can fill the
  whole grid from a seed; what it writes is an ordinary file you can open and edit.

## The guest SDK, `oag-ext` (`crates/ext` in the engine)

Full API reference of `oag-ext` and `oag-ext-abi`: <https://openantigrav.pages.dev/mods/sdk/>.

Rust, `no_std`, no `alloc`, no `unsafe`. Implement `Extension`, declare the state with
`blob!`, name the type in `export!`.

- `Observation`: `tick()`, `course_length()` (one lap, units, 0 without a course), `title()` (a `u32` to compare with `title!("wipeout-hd")`, the slugs of a manifest's `titles`; Pulse PSP and PS2 are one title; 0 if the host says none), `craft(slot) -> Option<Craft>`, `crafts()`, `events()`, `track()`.
- `Track`: `whole()`, `speed_pad(i)`, `weapon_pad(i)`, `trigger(i)`, `path(i)`, `route(i)` and
  their counts (`speed_pads()`, `weapon_pads()`, `triggers()`, `paths()`, `routes()`); each
  entity has `prop(key)`, `to_world()`, `bounds()`. A route (a way from a fork back to the lap)
  carries the properties of the spline paths it drives, so `route(r).prop(prop!("pit"))` finds
  the route through a path tagged `mod_pit`.
- `Craft` (a view): `slot()`, `is_person()`, `fire_held()`, `is_racing()`, `is_shielded()`, `in_transit()`,
  `lap()`, `laps_target()`, `shield()`, `shield_max()`, `speed_kmh()`, `speed()` (track units a second, what
  distances along the circuit are in; over `TICKS_PER_SECOND` it is units a tick), `pickup()`,
  `progress() -> Option<f32>` (units along the lap in `0..course_length`, just under a lap on the grid behind the line, `None` before its first
  fix; last tick's), `place()` (1-based, as the HUD shows), `aim_at(slot) -> Aim` (where that
  craft sits in this craft's own frame: `ahead()`, `across()`, `above()` in world units quantised
  to 2, and `in_cone(range, spread)`, ahead and within `spread` (a tangent: 0.3 is about 17
  degrees) of the forward axis; zero for itself, an empty slot or a slot past 7; `Race::with_aim`
  sets it in the native harness), and `position()`, `forward()`, `up()`, `velocity()` (each `[f32; 3]`, world units, the
  body as the simulation held it at the end of the tick before the call, bit-identical in a replay and a
  rollback; zero for an empty slot; read-only; the length of `velocity()` is `speed()`; `Race::with_pose`
  sets them in the native harness; `examples/rival-cue` reads them). A guest has no `sqrt`: compare
  squared lengths and use dot products.
- `Event`: `WallContact`, `PickupFire`, `PickupAbsorbed`, `SpeedPad{pad}`, `WeaponPad{pad}`,
  `TriggerEnter{trigger}`, `TriggerExit{trigger}`, `Hit{amount, weapon}`, `Mod{slot, from, channel, value}`,
  `TransitEnd{slot}` (on the exit tick's own call), `Clearance{slot, fits, ahead}` (the answer to last
  call's `probe_clearance`). The lifecycle events, each with the craft's `slot`: `RaceStart` (the call of
  the tick that releases the thrust, one per craft), `LapComplete{lap}` (the lap just completed, 1 for the
  first), `Finish{place}` (once per craft), `Destroyed` (the explosion began, once per destruction) and
  `PutBack` (a rescue, a reset zone or the Eliminator's return; a `transit` ends in `TransitEnd`). All but
  `RaceStart` arrive in the first call after the race decided them, so the tick is the engine's own and a
  replay or rollback delivers them on the same ticks; `examples/milestones` shows each. At most 32 per
  call; the `Mod` events come first.
- `Reply`: one method per command, `Result<(), Refused>`. `Refused` is `Full` (96 commands),
  `Repeated` (a second per-craft thrust, shield, pad, route, transit, scale-speed or probe command), `Range`, `HudItems`
  (more than 32 text/icon items per craft per tick), `Pool` (the reply's string pool is full: a name sent twice in a tick is stored once), `Pickup`,
  `PickupTint` (`hud_tint` of the pickup), `Emits` (more than 4 `emit`s this tick).
  Handle or `let _ =` it on purpose; the host would fault on what the SDK refuses.
- `Slot` and `Craft`: a command naming a slot takes a `&Craft`, so an empty slot cannot be named.
- `blob!`: little-endian, field order, no padding; integers, `f32`, `bool`, fixed arrays,
  nested `blob!` structs.
- `title!("wipeout-hd")`: compile-time key of a title slug, for `Observation::title()` (a per-title portal colour, say). `Race::with_title` sets it in the native harness.
- `prop!("name")`: compile-time key (FNV-1a 32) for a track property; `entity.prop(key) -> Option<f32>`.
- `Line`: fixed-size text buffer with `time(ticks)` and `number(n)`, no allocator.
- `oag_ext::lap`: `ahead(progress, units, length)` (a place on the lap `units` on, taken round the line, in
  `0..length`) and `gap(from, to, length)` (how far on `to` is the short way round, negative once past it). Use
  them for every sum or difference of two progresses: the start line is between them as often as not.
- `oag_ext::test::Race<E>`: native test harness (`with_craft`, `with_course(length, slot, progress, place)`,
  `set_progress(slot, progress)` to fly a craft on between two ticks, `with_track`, `event`, `tick() -> Vec<Command>`, `state()`), feature `test` as a dev-dependency.

Minimal complete guest (Wall Penalty, trimmed):

```rust
#![cfg_attr(not(test), no_std)]
use oag_ext::{Event, Extension, Observation, Reply, Slot};

oag_ext::blob! {
    pub struct Curses { pub countdown: [u16; 8] }
}

pub struct WallPenalty;

impl Extension for WallPenalty {
    type State = Curses;
    fn tick(obs: &Observation<'_>, state: &mut Curses, reply: &mut Reply<'_>) {
        for event in obs.events() {
            if let Event::WallContact { slot } = event
                && let Some(left) = state.countdown.get_mut(slot.index())
            {
                *left = 90;
            }
        }
        for (index, left) in state.countdown.iter_mut().enumerate() {
            if *left == 0 { continue; }
            *left -= 1;
            if let Some(craft) = Slot::new(index).and_then(|s| obs.craft(s)) {
                let _ = reply.scale_thrust(&craft, 0.25);
            }
        }
    }
}

oag_ext::export!(WallPenalty);
```

**Choosing its races.** Override `fn wants_race(race: &RaceInfo) -> bool` (default `true`) when
the mod belongs to some races only. It is asked once at race load, on a fresh instance, before
anything of the mod is loaded for that race; `false` means the mod does not exist in that race:
no `tick`, no state, no pickup, no HUD, sound, effect or shader of its own, and the race is not
marked modded on its account. `RaceInfo` has `title` (`title!("wipeout-hd")`), `class`
(`channel_key("venom")`, 0 for none), `mode` (`RaceMode::{TimeTrial, SpeedLap, Zone, SingleRace,
Eliminator, Tournament, Head2Head, Detonator, ZoneBattle}`), `weapons`, `campaign`, `people`, `crafts` and
`options` (your `sim` picks). Decide from those alone: it sees no state, craft or track. A
trap, an exhausted fuel budget or an answer other than run or skip leaves the mod out of the
race by name. Slipstream: `race.weapons && matches!(race.mode, RaceMode::SingleRace |
RaceMode::Tournament)`. Test it with `oag_ext::test::wants_race::<MyMod>(&info)`. Without
the override the mod runs in every race it is on for, as it always did.

`Cargo.toml` (own workspace, `[workspace]` empty table): `crate-type = ["cdylib"]`,
`oag-ext` as a dependency and, with `features = ["test"]`, a dev-dependency; release
profile `opt-level = "s"`, `lto = true`, `panic = "abort"`, `codegen-units = 1`,
`strip = true`. `.cargo/config.toml`: `[target.wasm32-unknown-unknown] rustflags =
["-C", "link-arg=-zstack-size=16384"]`. `oag-ext` is a git dependency on the engine's `main`,
`{ git = "https://github.com/topaxi/OpenAntiGrav", branch = "main" }` (not on
crates.io), so a stand-alone clone builds against the newest SDK; `cargo update -p
oag-ext` picks up a newer one. Inside the engine checkout
`assets/mods/.cargo/config.toml` patches it to the engine's `crates/ext`, so a guest
under `assets/mods/` always builds against the SDK in that tree.

## Random numbers: `random`, `random_below`, `random_unit`, `chance`

Each module has **a stream of its own** (the host's `oag_core::Rng`), seeded from the race
seed and the mod's id, kept with the state blob, hashed and rolled back with it: a replay, a
rollback re-run and a client's prediction draw the same numbers in the same order, and no
other module's draws (or the race's own `Rng`, which the AI and pickup rolls read) ever move
it. A second mod, or another load order, leaves your sequence as it was.

- `random() -> u32`: the next number.
- `random_below(n) -> u32`: `0..n`, every value equally likely (rejection sampling; may take
  more than one number). Panics on `n == 0`, which faults the module. **Use it, never
  `random() % n`**, which favours the low values.
- `random_unit() -> f32`: `[0, 1)`, never 1.0.
- `chance(p) -> bool`: `true` with probability `p`; always takes exactly one number.

**Call order is behaviour.** A module that draws one more or one fewer number, or in another
order (or rolls for a different set of crafts), plays a different race: change it only with
a new mod version. Draw in a fixed order (slot order, not an iteration over a hash). A draw
inside `wants_race` is a fault (the check sees the race description alone); the view call of a
tick (a `view` pick that differs) draws from a copy of the stream and leaves it where it was.
Under `oag_ext::test::Race`, `with_seed(n)` seeds a stand-in stream: a test's numbers are its
own, not the host's. `gusts/` is the example.

## Log lines: `oag_ext::log`

`log::debug("text")`, `log::warn(..)` or `log::log(Level::Trace, ..)` writes one line under
your mod id: `mod <id>: <text>` in the engine's log. The call has **no result**, so you cannot
see whether it was emitted, and the race plays the same either way. The host emits only in a
debug build or with `OAG_MOD_LOG=1`; it keeps 8 lines a tick, 256 bytes a line and 256 lines a
race, and says once at `warn` when it dropped some. `Info` is written at `debug` (a mod never
adds an `info` line). Lines are not state: do not format numbers to feed back to yourself.
A faulting tick's lines still arrive. Under `oag_ext::test::Race`, `oag_ext::test::take_logged()`
returns `(level, text)` pairs (1 error ... 5 trace). `gusts/` logs a line when a gust starts.

## Hard rules (the host enforces them)

- **Core wasm only.** Imports: only the `oag` namespace, and it offers two, `rng_next` (the
  SDK's `random()` and helpers, below) and `log` (`oag_ext::log`, below). No WASI, threads, atomics. A module importing anything
  else, or either with another signature, is refused at load, naming the import.
- **One call per tick, fresh instance.** Nothing in module memory survives. State lives in
  the host-owned blob (`state_bytes`), which the host hashes, snapshots and rolls back.
- **Events are one tick late**; commands act on the tick being called.
- **No timers.** A held effect (`scale_thrust`, `hold_shield`, `scale_slot_pads`, HUD
  outputs, weather) is re-sent every tick it should hold; race-wide `scale_pad` and
  `pickup_roll` hold until replaced.
- **Determinism.** `f32` only, no `f64` maths that feeds a command, no `mul_add`, no
  platform transcendentals; the host canonicalises NaN and the SDK refuses non-finite
  values. No clock, no randomness the host did not give: draw it through
  `oag_ext::random()`, `random_below(n)`, `random_unit()` and `chance(p)`, never an `f64`, a
  counter in module memory or a hash of the tick.
- **Fuel:** 200,000 units per tick, instantiation included (Wall Penalty uses about 1,000 to
  2,500; Energy Turbo about 8,000 to 14,000). Checked at function entry and loop headers.
- **Memory:** `memory_pages` 1 to 256; the SDK's I/O buffer is 4,096 bytes, its track
  region 32 KiB, so keep `memory_pages = 2` and the 16 KiB stack.
- **A fault turns the module off for the rest of the race** (the tick it faulted on is
  hashed). Causes: out of fuel, any trap (`unreachable`, out of bounds, stack overflow), a
  refused reply (NaN, a factor out of range, a slot with no craft, more than 96 commands,
  more than 16 `fire_effect` / `fire_mod_effect` in one tick, `tick` returning non-zero), or a
  rule the host can check only as it applies the reply (an `emit` past 4 a tick or on a channel
  your mod does not publish; a pickup command from a module that does not own the pickup, or from
  a mod with no `[pickup]`). The commands of that call are discarded, **all of them**, and the
  blob keeps its prior value. What the module held for the whole race is handed back: its
  `scale_pad`s return to 1.0, its `pickup_roll` ends, and a mod pickup a craft still holds
  becomes the weapon the pad drew (rolled) or is taken away (given).
- **Refused at load, by name** (the mod is left out, or its manifest does not parse and the MODS
  page shows why): a wrong `api`, `memory_pages` outside 1 to 256, `state_bytes` over 1,024,
  an `[extension]` with neither `[extension.rules]` nor `[extension.track]`, an `[icons]` name
  over 48 bytes, a `state_bytes` written in the manifest that differs from the guest's `oag_state_len`, and an export
  (`tick`, `oag_io`, `oag_track`, `oag_state_len`, `oag_wants_race`, `oag_abi`) that is not `() -> i32`.
- **Event caps.** A tick delivers at most 16 `mod` events from modules and 8 from the track's
  triggers, each class apart; past a cap the later in sorted order (channel, slot, sender,
  value) are dropped, counted and logged by the host, never a fault.
- **Layout revision.** `oag_abi()` returns `(1 << 8) | REVISION` (8 now; ABI 1 is edited in place before release, so rebuild every module against the engine you run: the event record is 16 bytes now). A module built for
  another revision is refused by name: rebuild against the engine you run.
- A pickup of the mod's own (`Pickup::Ours`): every mod that declares a `[pickup]` has a kind of its
  own (up to 32 a race, in mod id order; the engine runs at most 4 simulation mods), so two mods
  hand out their own at once. You only ever give, clear and roll yours; `pickup()` reads your
  kind as `Pickup::Ours` and another mod's as `Pickup::Other(kind)`; `pickup-fire` and
  `pickup-absorbed` reach you only for your kind. A mod that gives, rolls or clears with no
  `[pickup]` is faulted. A race without weapons refuses it. It draws the look of `[pickup]`; there is no implicit Turbo
  icon. `reply.pickup_look(&craft, Icon, Colour)` (command 22) overrides it for one tick:
  `Icon::{Title(Weapon), Mod(ModIcon::new("name"))}`, `Colour::{Title(Weapon), Rgba(Rgba)}`,
  with maps `icon::title::TURBO`, `colour::title::SHIELD` and so on for every weapon. A
  title colour is that title's own backdrop row (Pulse, HD, Omega); the title's fade-in,
  overshoot, size pulse and fade-out play on any look; the last look is kept for the
  fade-out. **Pure has no backdrop colour widget: both colour kinds draw nothing there** (its backdrop is a striped model, its mod icon a PNG on it); 2048
  keeps its backdrop as authored. `hud_tint` of `HudElement::Pickup` is refused
  (`Refused::PickupTint`; a raw record faults the module): use `pickup_look`. `hud_shake`
  on `Pickup` still works.

## What is hashed and what is an output

| Hashed (simulation; both sides must agree) | Output (drawn or heard, never hashed) |
| --- | --- |
| `emit` (the queue it feeds), `scale_thrust` (0 to 2), `shield_delta`, `give_pickup`, `clear_pickup`, `pickup_roll`, `scale_pad` (0 to 2, race-wide), `scale_slot_pads` (0 to 2), `give_shield`, `hold_shield`, `clear_shield`, `prefer_route`, `transit`, `scale_speed`, `probe_clearance` (its pending answer), `blast_push`, `stun`; the state blob; the fault flag and tick | `play_cue`, `play_mod_sound`, `raise_warning`, `fire_effect` / `fire_mod_effect` (together at most 16 a tick), `fire_mod_effect_at` (at most 48 a tick), `pickup_look`, `hud_tint`, `hud_shake`, `hud_bar_extra`, `hud_text`, `hud_string`, `hud_icon`, `hud_mod_icon`, `set_weather`, `set_sun`, `grade_sky` |

An output must not feed back into the state: a HUD that reads the simulation is fine, a
rule that depends on what was drawn is not possible. HUD elements: `Speed`, `Thrust`,
`Energy`, `Pickup`, `Position`, `Lap`, `Time`; a title with no widget draws nothing. Text
and icons sit at one of nine `Anchor`s via `HudPlace`, at most 48 bytes a string.
**`prefer_route(&craft, route)`** (command 21): at its next fork the craft's driver takes
`route` (below `track.routes()`) instead of its coin's draw, if the route leaves that fork and
the driver can drive it; the host still throws the coin. Re-send it every tick it should hold.
It moves a driver only (an AI craft, or a person's Autopilot); the AI drives the route with the
player's physics. `checkpoint-circuit/` sends low AI craft down its pit lane with it.

## Incoming warning: `raise_warning`

- **`reply.raise_warning(&craft, WarningIcon)`** (command 37): lights the title's incoming-weapon warning on that
  craft's person's HUD, the one a rocket fired behind them raises: the icon's group (background and icon) for 2.0 s,
  blinking at 4 Hz. `WarningIcon::{Rocket, Missile, Quake, Cannon, Plasma, LeachBeam, Repulser, Shuriken}` are the
  rear slot (a threat behind), `Mine` and `Bomb` the forward slot (a threat ahead); the icon fixes the group.
  **`reply.raise_mod_warning(&craft, WarningSide::{Rear, Forward}, "name")`** is the same with an icon of your own:
  `name` is a key of your `[icons]` (a PNG or SVG; an SVG is rasterised at the warning slot's pixels, so prefer one
  with a tight `viewBox`), you choose the group, and the host draws that group's backdrop and fits the art, aspect
  kept, to the box of the title's rear rocket / forward mine icon (the rear box is squarish; the forward one is the
  mine's wide, short row of dots, so author wide art for it). A name your `[icons]` does not declare faults the
  module, naming it (`Refused::Range` for one over 48 bytes, `Refused::Pool` when the string pool is full); art
  the host could not read draws no warning and the load report says so. **Send it once, on the tick of the cause, never every tick**: a raise restarts
  the timer and a timer restarted every tick is never lit. Drawn only where the original draws these warnings:
  Pulse (PSP and PS2), one view and one person, in Arcade, Tournament, Eliminator and Head-to-Head, for the
  craft the person flies; anything else (another craft, title, mode, split screen, network seat) drops it, with
  no fault. `Refused::Full` is the title icon's only refusal. Output only. `oag.slipstream` raises its own
  `portal-warning` glyph (`icons/portal-warning.svg`) on the rear group for a person a craft goes through the portal
  behind and lands ahead of (`warn_overtaken`); test it with `Command::RaiseWarning { warning: Warning::Mod { .. } }`
  in a native `oag_ext::test::Race` (`oag_ext::{Warning, WarningSide, ModIcon}`).

## View outputs: `screen_fill`, `fov_offset`, `fire_mod_effect_ahead`, `stop_mod_effect`, `draw_beam`

Outputs only (drawn, never hashed); re-send each tick they should hold. A slot with no craft is a
fault (the SDK takes a `&Craft`).

- **`reply.screen_fill(&craft, Rgba)`** (command 30): washes that craft's view; the colour times its alpha is added over
  the picture, summed with the title's own flash if one runs. A split-screen seat wears only its own slot's.
- **`reply.fov_offset(&craft, degrees)`** (command 31): vertical field of view plus `degrees`, within
  `MAX_FOV_OFFSET_DEG` (30) either way, before the player's FOV setting's aspect fit. `Refused::Range` out of it.
  Drawn between two ticks' values on a display faster than 60 Hz, so send a ramp, not a jump: a step of 20 degrees
  on one tick is a visible snap (`oag.slipstream`'s `Flight::widening` is one curve from the approach to after the exit).
- **`reply.fire_mod_effect_ahead(&craft, "portal", Distance)`** (command 32): your `[effects]` entry `portal` (a key, not a place) played
  at the middle of the road `distance` ahead (`Distance::Units(60.0)`, `Seconds`, `Lap`, `Progress`, `Trigger`), standing
  in the world for the effect's lifetime (a PNG `texture`, one emission, `speed = [0, 0]`, `lifetime = [150, 0]`): a
  camera-facing sprite, e.g. a half disc. The sprite is centred on that point (road level, lifted a little), so put a half disc's flat edge on the PNG's middle row with the disc in the upper half, or the road hides it; on a pale track use `alpha-over` in a deep colour (additive washes out). Counts toward the 16 effects a tick. Not a mesh (a shader may draw it, see "Shaders"); nothing draws if the distance
  does not resolve. Test with `oag_ext::test::Race`; the engine side is `tests::extension_view`.
- **`reply.stop_mod_effect(&craft, "portal")`** (command 38): ends, at once and particles and all, the surfaces of your
  `[effects]` entry `portal` that you placed for that craft with `fire_mod_effect_ahead` before this tick (a portal
  that closes, a marker picked up). None standing is not a fault. Without it a surface stands for its TOML's `lifetime`.

- **`reply.screen_fill_shaded(&craft, Rgba, "wormhole")`**: the fill through your shader (a key of `[shaders]`), `Rgba` its `input.colour`, alpha over
  or added as its header says.
- **`reply.draw_beam(&craft, to, Rgba, half_width, Option<&str>)`** (the shader's key) (command 34): a ribbon facing the camera from the
  craft to the craft in `to`, this tick; `None` is the flat colour. Nothing draws while either is out of the world. At most
  16 a tick (`Refused::Beams`), `half_width` in `(0, 32]`, never to itself (`Refused::Range`). `Aim::in_cone` picks a
  target; add `shield_delta` and it is half a Leach. Example: `tether/`.
- **`reply.set_shader_param(&craft, "wormhole", index, value)`** (command 35): scalar `index` of a shader in that craft's view.
  It **holds** until you send it again, until the fill through that shader stops (the first tick you send none), or until
  your module faults: send a constant once, and only what moves each tick; unset it is the header's default. One command
  a scalar: four scalars do not fit one 12-byte record.

## A projectile of your own: `fire_mod_effect_at`, `blast_push`, `stun`

The engine flies no mod projectile: you keep it in your state blob (position and velocity as
`[f32; 3]`, owner, target, age; about 30 bytes a rocket, so 1024 bytes hold about 30) and move
it each tick yourself, reading where crafts are with `Craft::position`/`velocity`/`up`. Your blob
is hashed and rolled back, so the flight is the same on every machine and in a replay. No
`sqrt`/`sin` in `core`: write a Newton square root and a short Taylor series (plain arithmetic
is bit-identical in wasm). `tests/hailstorm/` in the engine repository is a whole homing weapon
built this way.

- **`reply.fire_mod_effect_at(&craft, "rocket", [x, y, z])`** (command 39): your `[effects]` entry
  played once at a world point, as `fire_mod_effect` plays it at the nozzle; send it every tick
  the projectile flies, and short-lived particles (`lifetime` of a few ticks to a second) are its
  trail. `craft` is whose it is (the firer). The point travels in eighths of a unit, within
  `MAX_POINT_COORD` (131071.875) either way (`Refused::Range` past it or not finite). At most
  `MAX_POINT_EFFECTS_PER_TICK` (48) a tick (`Refused::Points`), a cap of its own. Output only.
- **`reply.blast_push(&craft, from, radius, power)`** (command 40): a weapon blast's push on the
  craft, as a Rocket's posts it: `(1 - d / radius) * power` away from `from`, `d` from the craft's
  nose point, nothing past `radius`. The craft's step drains it this tick with the blast's own
  0.5 s stun; a running Shield refuses it. `radius` in `[1/16, 4095.9]` (sixteenths of a unit),
  `power` in `(0, 4096]`, and `from` within `radius` of the craft's position along each axis
  (it travels as 127ths of the radius): `Refused::Range` otherwise. Several for one craft add.
  For scale, a title's Rocket pushes about 20 over a 30-unit radius on a craft of mass 1.
- **`reply.stun(&craft, seconds)`** (command 41): `seconds` (0 to `MAX_STUN_SECONDS`, 2) more of
  the collision stun (no thrust, less grip); this tick's step spends a 60th of it. A running
  Shield refuses it. One a craft a tick (`Refused::Repeated`): sum your hits first.
- Damage is `shield_delta` (one a craft a tick, so sum it too). A craft not racing or in a
  `transit` takes no push and no stun. Both are hashed (they move the craft).

## Shaders

A `fx/name.wgsl` of WGSL (a `.wesl` is read as WGSL: no `import`). Leading `//!` lines are a TOML header, the rest
defines `fn mod_fragment(input: ModInput) -> vec4<f32>`, straight alpha in gamma space; the engine converts it for the
title's target and writes colour alone.

```wgsl
//! blend = "add"              # "alpha" (default) or "add"
//! texture = "fx/noise.png"   # optional, for mod_texture
//!
//! [[param]]                  # up to 4: fn param_<name>() -> f32
//! name = "speed"
//! default = 2.0

fn mod_fragment(input: ModInput) -> vec4<f32> {
    // input.uv (0..1 across the surface, y down), input.screen_uv, input.world, input.colour, input.time,
    // input.between (-1..0: how far short of this tick the frame is drawn)
    // craft_frame() (the view's own craft in eye space: right, up, back, place),
    // eye_ray(input.screen_uv) (that texel's ray in eye space, z -1)
    // view_aspect() (the view's width over its height: a circle on screen_uv needs uv.x * view_aspect())
    return input.colour * mod_texture(input.uv + vec2<f32>(input.time * param_speed(), 0.0));
}
```

- Colour out is gamma-authored 0..1: stay in it and a shader looks alike on every title. A channel above 1 is an
  HDR highlight on Omega's and 2048's float scene (it reaches the bloom and the tonemap, and survives
  `engine_texture`); on Pulse's 8-bit target and HD's encoded scene it is white. Below 0 is 0 everywhere.
- Also: `camera_cut()` (this tick cut the camera, below), `engine_texture(uv)`, `engine_texture_bound()`, `engine_uv(world)`: the view `portal_view` asks the engine for
  (below), gamma-authored and opaque; transparent black and unbound for a view without one, so **always draw a fallback**.
  `engine_uv` of a point behind the picture's camera is far outside it and `engine_texture` reads it as transparent black.
- Drawn on: a particle (an emitter's `shader = "<name>"`, no `texture` beside it), a fill, a beam,
  and a **track surface**: an art mesh with `oag_shader = "<name>"` (Blender object panel, *Shader*)
  in a track file of the same mod. No module needed; the material is drawn first and stays when the
  shader is missing or refused (one report line); a mod switched off takes its tracks with it.
  Keep such meshes unlit (`oag_lit` off): the shader gets no scene lighting. Opaque
  and cut-out materials only (a cut-out's holes are kept); `alpha`, `additive` and `unblended`
  materials are left out with a report line. `surface_texture(uv)` reads the
  material's texture (white elsewhere), `input.uv` is the mesh's own, `input.colour` its vertex
  colour. Scalars are the header's defaults; no `engine_texture`; not on moving meshes or pad
  plates; no glow. The shader changes no state hash and does not make the mod MODDED. The player
  can turn every mod shader off (GRAPHICS, `MOD SHADERS`), so a track must read without it: a surface
  then shows its own material, a `screen-fill` through a shader draws nothing, a beam through one is
  a flat ribbon, and an effect's `shader` emitters draw nothing.
- `smoothstep(lo, hi, x)` keeps `lo < hi`: WGSL defines the reversed form, but Vulkan and Metal leave it undefined.
  A falling edge is `1.0 - smoothstep(lo, hi, x)`. Never `lo == hi`.
- **No loop of any kind** (`for`, `while`, `loop`): one that never ended would hang the GPU, so all are refused. Write
  the steps out or call a helper several times. Helpers that call helpers multiply, so a function's work is counted
  through its calls (its expressions and statements plus each callee's, once per call) and one over 32,768 is refused
  by name; Slipstream's tunnel is about 1,300. Also refused: your own bindings, entry points, an `override` with no
  default, an array over 64 KiB, a file over 64 KiB.
- A refused file draws nothing (never a flat colour), the load report quotes naga's error with your file's line
  numbers, and the race runs. A guest can't tell; check the report.
- Contract: engine `docs/architecture/wasm-extensions/mod-shaders.md`. Examples: `tether/fx/*.wgsl`, `window/fx/window.wgsl`.

## A second camera: `portal_view`

**`reply.portal_view(&craft, (entrance, exit), radius, update, generation)`** (command 36): `craft`'s view wants what its
camera sees through a portal pair at two lap progresses (track units, from `Craft::progress()` wrapped by
`Observation::course_length()`, never below zero). Re-send it each tick it should hold. Never hashed.

- **The exit can be a trigger**: `reply.portal_view_to_trigger(&craft, (entrance, trigger), radius, update,
  generation)` names it by a track trigger's index (as `trigger-enter` and `Distance::Trigger` count them), so a
  portal whose far end is on a fork's route shows the route's deck, not the ring under it. A trigger the track lacks
  asks for nothing. The entrance is always a progress.
- `radius`, whole world units from 1: how far your surface reaches from the entrance's centre; a portal out of the view
  draws nothing and costs nothing.
- `ViewUpdate::Continuous` draws one more scene every frame it is in view. `ViewUpdate::Once` draws one snapshot, and
  another when `generation` (under `MAX_VIEW_GENERATION`) changes. The same picture at a different rate: a quality row is
  these two and a shader with no view.
- Read it with `engine_texture(engine_uv(input.world))`: that stays on the surface under both updates, `screen_uv` only
  under `Continuous`. A sprite is centred on its point, so half of it is under the road.
- **One extra scene a frame at most**: the first seat with the portal in view has it; every other view of a split, and a
  later window, gets `engine_texture_bound()` false. Your shader's fallback is what they see.
- No mod shader draws inside the view, so the far side of a portal does not show your surfaces.
- **Your own craft's transit**: while it is out of the world its camera flies on, along the framing it has at the
  exit carried back to where the craft stands, and its `portal_view` is seen from that seat. So
  `portal_view(&craft, (craft.progress(), exit), ..)` for the craft in the transit, with `exit` the transit's own,
  shows from 16 ticks in the picture the camera has on the exit tick, and a screen fill can show it with no cut:
  `engine_texture(input.screen_uv)` (`Continuous`, or a `Once` whose `generation` you change then).
- **A backdrop** (`//! fill = "backdrop"` in the shader's header): a `screen_fill_shaded` through it is drawn before
  the crafts and, where its alpha is 0.5 or more, in place of the world: everything drawn after it is hidden there
  but the view's own craft, which is drawn in front of it even while it is out of the world in a transit (hull and
  flame shapes; no boost plume, particle exhaust or trail). Under 0.5 it is an ordinary fill over everything,
  so fade it out below that. **`mod_fragment` runs once per pixel of an ordinary draw and twice per pixel of a backdrop
  fill** (the backdrop draw and the fringe draw each run it, then discard by alpha), so keep a backdrop shader cheap; its alpha is written as you
  return it (colour is clamped, alpha is not), so keep it in 0..1. Cut your own geometry round the craft with `craft_frame()` and
  `eye_ray(input.screen_uv)`: `oag.slipstream`'s `fx/wormhole.wgsl` is a tunnel done that way.
- **A scalar that moves** is stepped a tick at a time: read it as `param_x() + rate * input.between` so a frame
  between two ticks draws the value between them. **At a cut** (a craft put elsewhere on this tick: a `transit`'s
  exit, not its entrance, where the camera flies on; a respawn) `between` still runs -1..0 for that tick's frames while
  the camera does not blend, so a shader that reads a count of ticks is a tick behind the picture for them.
  `camera_cut()` is true on those frames (whatever the draw alpha): take `0.0` for `between` when it holds, e.g.
  `let b = select(input.between, 0.0, camera_cut());`.
- A view at the top of a loop is upside down, because the road is. Check where your exit lands. Example: `window/`.

## Sounds: `play_mod_sound`

Heard, never hashed. **`reply.play_mod_sound(&craft, "portal-open", SoundMode::Once | Loop | Stop)`** (command 33): your
`[sounds]` entry `portal-open` (a key) from that craft, placed like a title cue on the craft (the player's own craft
dry, the others positioned, HRTF or rear cue as the player chose; through the master trim and limiter, so keep
peaks well under full scale). `Once` plays each time it is sent. `Loop` starts a loop that follows the craft and is
left alone if already running, so re-sending it every tick is harmless; `Stop` ends it. The host ends a loop when
the module faults, the craft's slot empties or the race finishes. Not counted toward the 16 effects. Name sounds
by what they are (`portal-open`) and keep the keys stable: a guest names a sound, an effect or a shader by its key, so
adding a file never renumbers the others, and a key the manifest lacks faults the module on its first send, naming
it and listing what the manifest declares (a key sent only from the view call is dropped with that call's outputs
instead of faulting). Name them in a `const` and test the consts against the manifest's keys, as
`assets/mods/official/slipstream/guest/src/tests.rs` does (`every_key_the_guest_names_is_in_the_manifest`). `Race` in `oag_ext::test` returns the commands; the
engine side is `tests::extension_sounds`, the format `docs/formats/mod-sound.md`.

## Moving a craft along the circuit: `transit`, `scale_speed`, `probe_clearance`

- **`reply.transit(&craft, ticks, distance, exit_factor)`** (command 27): the craft leaves the
  world for `ticks` (1 to 600): frozen where it was, not stepped, not drawn, not collided with,
  not hit or locked, its controls and pickup presses ignored, its reset triggers held. Then it is
  put at `distance`, on the road's middle at flying height, and stepped from there the same tick, at
  `exit_factor` (0 to 2) times its entry speed. Its camera is seated behind it on that tick. Laps count through the jump; a finish in it is timed at the exit tick. Not if the lap's half-way gate is still shut (a lap entered by a late jump, not yet driven past its middle): that crossing is no lap and no finish, as for a driven one.
  `TransitEnd{slot}` arrives on that call. `Refused::Range` for a craft not racing or already
  `in_transit()`; the host faults the module if the distance does not resolve on this track.
- **`Distance`**: always forward and under a lap. `Units(u)`, `Seconds(s)` at the speed it has
  when the command lands, `Lap(share)`, `Progress(p)` (a place on the lap, units from the start
  line), `Trigger(n)` (the course point nearest track trigger `n`'s centre). The exit must be on
  the course ring (the track's spline): a track portal pair is two trigger volumes and a spline
  through both, its stretch between never driven. A `Trigger(n)` whose centre is nearer a fork
  route's samples than the ring's lands on that route (the craft on the route, its driver on the
  route's line); the other distances are shares of the ring and land on it. Exits off the spline
  are not supported.
- **`reply.scale_speed(&craft, factor)`** (command 28): velocity times `factor` (0 to 2), once,
  at this call; a `transit` the same call takes its exit speed after it.
- **`reply.probe_clearance(&craft, distance, radius)`** (command 29): does a half disc of
  `radius` (up to 64) standing across the track at `distance` fit (track at least `2r` wide, no
  geometry between its centre and rim)? `Clearance{fits, ahead}` answers at the next call. Send it
  each tick you need a fresh answer (e.g. while the craft holds your pickup) and gate the fire on
  the last answer.
- All three are hashed (simulation), one of each per craft per tick.

## Events between mods: `emit` and `Event::Mod`

**`reply.emit(&craft, channel!("<mod id>/<name>"), value)`** (command 23) sends `value` on a
channel about a craft. Every module (the sender too) gets `Event::Mod { slot, from, channel,
value }` on the **next** tick, whatever order the modules run in: the queue is sorted by
channel, slot, sender and value, so no module's id changes what another sees. Rules the host
enforces, each faulting the module by name:

- the channel must be in the sending mod's `[channels] publishes` (no table, no `emit`);
- at most 4 `emit`s per module per tick (`MAX_EMITS_PER_TICK`; the SDK refuses a fifth with
  `Refused::Emits`), and at most 16 `mod` events are delivered in a tick (chosen, not measured).

`channel!` is the same compile-time FNV-1a 32 hash as `prop!`; `from` is `channel!("<sender's
mod id>")`, or `TRACK_SENDER` (0) for a track trigger. The queue is race state (hashed). Test
two modules natively with `Race::hear(sender, &command)`, which turns one `Race::tick`'s
`Emit` into the next one's `Mod` event.

**A track needs no module to send.** A trigger Empty with a custom property `oag_emit =
"<mod id>/<name>"` (Blender panel: **Emit**; the scene's **Channels published** lists it) sends
that channel when a craft enters it: modules hear it with `from == TRACK_SENDER`, and the track
file's `[channels] publishes` must name it. **A glTF art animation with `oag_on = "<channel>"`**
(Blender panel: **Start on**; objects sharing an `oag_anim` name must agree) holds its first
key until the channel fires, then plays from there. An optional `oag_on_value = <number>` (panel:
**Start on value**) starts it only on an event carrying exactly that value; absent starts on any.
An animation that also moves a floor or a wall moves the collision with it ("Collision that moves"
below). There is no per-viewer filter (pulse only for the
viewing player's craft): the scene is shared across split-screen views, so it would need per-view
animation state.
`checkpoint-circuit/` publishes `oag.checkpoint-circuit/checkpoint` (the gate's number) and is the
`oag_on` example: each gate's lamp band (`checkpoint_circuit.py`, `oag_on` + `oag_on_value` = its
gate number + `oag_loop = "clamp"`, scale keys 1, 7, 37 at 60 fps) swells for a moment when a
craft, the AI's too, clears that gate. Things it taught: without `oag_on_value` every `oag_on`
starts on any event of the channel; keys restart on each firing; an object's origin is its pivot,
so build the mesh on its own origin and place it with `matrix_world`; the bake lights it like any
art, so set a self-lit part's `Col` after the bake.

## Build, test, run

1. `rustup target add wasm32-unknown-unknown` once.
2. In the mod's `guest/`: `cargo test` (native, through `oag_ext::test::Race`; no wasm toolchain).
3. `guest/build.sh` builds the release wasm and copies it to `ext/<name>.wasm`. **Commit the
   built wasm**: a player never builds. Rebuild and recommit after any SDK or ABI change.
   From an engine checkout, `just check-guests --strict` (also in the engine's `just` gate and CI)
   runs every guest's tests and fails on a committed module that is not what its guest builds;
   `just rebuild-guests` rebuilds every module in one command after an SDK, ABI or toolchain change.
4. From an engine checkout (this repo is its submodule at `assets/mods/examples`):
   `just play` builds with the `extensions` feature and finds the examples. Mods run by
   default; `OAG_NO_EXTENSIONS=1 just play` builds without. `OAG_MODS=<dir list>` replaces the whole search path.
5. Turn a mod on or off on the MODS page. `just pack-mod <folder>` writes a `.oagmod`.
   RACE AGAIN and RESTART RACE start the race again with the modules and files it was loaded
   with: after rebuilding a module or editing a mod file, leave to the menus and launch again
   (turning a mod on or off, or changing a pick, loads it anew).
6. Debugging: the `Dev` overlay shows per module fuel and the fault tick; the boot log and load
   report name a module left out, a missing asset or an effect that drew nothing.

## Saved picks: `mod_settings`

A mod page row (a `[[page]]` of the mod's `menu.toml`) names `setting = "mod.<id>.<key>"`.
The pick is saved to `settings.toml` as a string:

```toml
[mod_settings."oag.example"]
track = "Vostok"
```

- **Own id only.** A row of mod `oag.example` may name `mod.oag.example.<key>` and nothing
  else (another mod's key, an engine setting such as `race.track`): the load refuses it,
  naming the mod and the key . A mod id carries dots and a
  key never does, so the key is what follows the last dot.
- **Kept while off.** Turning a mod off on the MODS page deletes nothing; turning it on
  restores its picks. There is no cleanup and no size cap.
- **Restart.** The table seeds the menu's rows when the menu opens, so a pick survives a restart.

## Texture packs

A PPSSPP pack needs no manifest: the engine recognises a folder or zip with `textures.ini`
at its root (or a folder holding `textures.zip`) as a mod `ppsspp.<name>` that starts off; a
player turns it on on the MODS page. A PCSX2 pack (`textures/<serial>/replacements/<hashes>.png`,
Pulse PS2 only) is recognised the same way as `pcsx2.<name>`. A download holding several packs
under a `Texture Packs` folder, as a folder or a whole `.zip`, offers each pack in it. Write an `oag-mod.toml` with `[texture-pack]` only to give
it a name, release and licence (`oag-mod init-pack <folder>` writes a starting one, with
`default-enabled = false` and `titles` from the pack's `[games]` serials; `just fetch-texture-packs` already does for the packs it fetches, and never
rewrites an existing one). It replaces a PSP disc's `.vex` textures (hulls, tracks), whole-image
`.mip` textures, the race HUD's sprite sheet and the fonts the HUD draws with by PPSSPP's key, at
the picture's own size (a PNG or a PPSSPP `.zim`; a font picture must be a whole multiple of the
atlas, the same on both axes, at most 8192 a side). While it is on it also draws the front end's
faces, art and 3D models (the Ship Select craft); on Pure the faces and art stay the disc's. Engine `docs/tools/mods.md`, "Texture packs".

## A texture file: `oag-textures.toml`

Replaces a game's pictures by the disc's own names, on every title, with no emulator. One table per
title beside `oag-mod.toml`; example: `repainted/`.

```toml
toml-schema = { location = "https://openantigrav.pages.dev/mods/schemas/v1/textures.tosd", version = "1.0.0" }

[wipeout-pulse]
"data/fe/images/pulse_logo" = "art/logo.png"
```

- Never guess a name: `oag-unpack textures <disc> <folder>` lists every picture of the player's disc
  with a thumbnail and the line to copy. Its output is game art: never commit it or copy it into a mod.
- Verify: `oag-unpack textures <disc> --check <mod>` fails on lines that do nothing on that disc and
  on PNGs the game refuses. Run it for every title the file has a table for.
- A PNG keeps the disc picture's shape, at most 4096 a side and 16 MiB. A mod ships only art of its
  author's own; a repaint traced from the disc's picture is still the disc's.
- Full rules: engine `docs/tools/mods.md`, "A texture file".

## Particle effects

`fx/<name>.toml` with `toml-schema = { location = ".../v1/effect.tosd", version = "1.0.0" }`,
`axis = "rear" | "up"` and up to 64 `[[emitter]]` tables (`duration`, `interval`,
`per-emission`, `lifetime`, `speed`, `spread`, `drag`, `gravity`, `live-cap`, `blend`, `size`,
`alpha`, `colour`, `texture`, `shader`, `streak`, `inherit-velocity`). `streak = <0..8>` draws
each particle as a bar from its last tick's position to this one's, reaching that many half-sizes
past each end; `inherit-velocity = <0..1>` is the share of the craft's velocity a particle keeps
(only where the effect is fired carrying one, as `trail-hitship` and `trail-hitship-red` are).
`tint = "trail"` redraws `colour` in the hue of the trail hit, on those two takeovers only
(author coloured stops and a white sprite; a grey stays grey). Both triggers can be taken over on
any title, HD, 2048 and Omega included, each separately. Plays at the craft's nozzle (hull back end). A texture is a
PNG of the mod or a disc texture by name (`{ entry = "...", name = "..." }`). A broken file
draws nothing and is named in the load report. Format: engine `docs/formats/mod-effect.md`.

## Effects that take over a trigger

A data-only mod can replace a disc effect: give an `[effects]` entry an `as`.

```toml
[effects]
flight = { file = "fx/flight.toml", as = "rocket-flare" }
flight-ps2 = { file = "fx/flight_ps2.toml", as = { trigger = "rocket-flare", title = "wipeout-pulse", platform = "ps2" } }
hits = { file = "fx/hit.toml", as = ["craft-blast", { trigger = "track-blast", title = "wipeout-pulse" }] }
```

`as` is a trigger name, a `{ trigger, title?, platform? }` table, or a list of either. No `title` is
every title in the manifest's `titles`; no `platform` (`psp`, `ps2`; only Pulse has `ps2`) every
pressing. Trigger names are the engine's, in kebab case, listed in `mod.tosd` (`types.trigger-name`):
the rocket's are `rocket-flare` (rides the Rocket), `track-blast`, `craft-blast`. Refused at load,
naming the entry: an unknown trigger, key or platform, a `title` outside `titles`, a pressing the
title lacks, an empty list, two claims on one trigger with the same title and platform. The most
specific claim wins within a mod (title and platform, title, platform, neither); between mods the
first in load order. A `texture` is a file of your mod (PNG or `.oagmask`) or a disc texture; a
`shader` key and `axis` are not used. It changes only the picture: no LAN or replay identity, and the
web page draws it. The MODS page shows EFFECTS under ADDS. A file that fails to load keeps the disc's
effect and the load report names it (`mod <id>: effect <name> left out: ...`). Check what loaded with
`RUST_LOG=debug`: `mod <id>: effect <name> (fx/...) plays on <trigger> in place of the disc's`.
Worked example: `oag.rocket-fx` in `OpenAntiGrav/official-mods`.

## Tracks, triggers and Blender

The `oag_track` Blender add-on lives in the engine at `scripts/blender/oag_track/` (zip it,
install as an extension, Blender 4.2+). A scene object is exported only when tagged with
`oag_kind` (`spline`, `floor`, `wall`, `start`, `speedup`, `weapon`, `trigger`, ...); an
untagged rendering mesh is art. Export writes `name.track.toml` plus `name.glb`.

- **Textures:** an image you author exports as an independent PNG beside the manifest, in
  every case: a PNG on disk is copied as it is, a PNG packed in the .blend is written out, and
  a generated, painted, JPG, TGA or EXR image is converted to an sRGB PNG (premultiplied alpha is undone) (data images marked
  Non-Color stay raw). Two images never share a file name (the second becomes `name-2.png`),
  one image used twice is one row, and an image whose file is missing refuses the export by
  name. A **host texture** (a disc texture named by entry and name, `Make Host Texture`) is
  only a reference and ships no pixels. To see the real pictures while authoring, run
  `just export-host-textures <your disc image> <your .track.toml or a circuit's .vex entry> <folder under data/>`
  and set the add-on preference **Host texture folder** to it: an import (or the panel's
  **Link Host Textures**) links each host image to its PNG as an external file. Every title
  exports (the title is the disc image you pass; 2048 takes its extracted folder, not the
  encrypted `.pkg`). On HD, 2048 and Omega a host `name` is the picture's path as the circuit's
  materials spell it (`/data/environments/03_track/hd_textures/dds/ds_speedup_cs.gtf`; leading
  separator, case and `\` against `/` do not matter, the extension is replaced by `.png`), not a
  `.vex` Texture node's name; list a circuit's names by exporting it whole and reading the
  folder. The add-on
  never keeps a host image packed (one you pack is unpacked within a second, and a save made with
  Automatically Pack on leaves it out), so no disc pixels reach your .blend or the mod; keep the exported
  folder out of the mod, too.
- **A loading screen of the track's own:** an optional `[loading]` table in the manifest (every
  key optional, files inside the track's folder, never `..` or absolute), each falling back on its
  own to the title's: `layout` (a screen-layout TOML with `screen = "loading"`, see engine
  `docs/formats/screen-layout.md`), `caption` (the circuit's name on the caption line),
  `feature_image` (a PNG, drawn at the layout's `feature-image` box: 896x480 on HD),
  `feature_title`, `feature_heading`, `feature_text`. Naming any feature key makes the track the
  feature (a key left out draws blank, the title's random feature is not run). A layout names
  what to draw (`draw = "image" | "text" | "label" | "corners" | "dots" | "clip" | "fill" | "meter" | "bars"`; `fill` is a solid
  rectangle from `at`, `size` and `colour`; `meter` is 2048's row of seven triangles filling with the load;
  `bars` is Pure's activity bars, with `heights`, `gap` and `after`; an element's `fade = [from, to]` fades it in
  over those frames; a layout may set `race_only`, `ground`, `fade_out` and `keep_shape` (only the ground grows over a window of another shape); `colour = "@Name"` is the front end's
  `FEGlobals` colour `Name`) in a `grid`
  of its own pixels, with `asset` and `source` role names the title resolves; an element it cannot
  resolve is skipped and named in the load report. An element's optional `edge = "top"` or
  `"bottom"` holds it to that window edge on a surface taller than the `grid` (title and footer
  marks); unmarked elements stay put, and a ground `fill` covering the grid grows by itself. Try it:
  `oag-game <disc> --loading-screen 0/1 --loading-step race --track-file x.track.toml --ticks 60 --screenshot out.png`.
  A whole title's screen is replaced the same way as any fallback file, by path:
  `overrides/wipeout-hd/Data/XML/LoadingScreen_HD.toml`, no `oag-mod.toml` key.
- **Preview pictures for Pulse's track screen:** an optional `[preview]` table,
  `pictures = ["one.png", "two.png"]` (PNG files inside the track's folder, never `..` or
  absolute). A track whose `host` is `wipeout-pulse` is listed after the disc's circuits in Pulse's
  Track Creation, its outline built from the spline; the pictures show in the hexagon
  slideshow. Without the table the screen shows the outline alone. Make your own pictures
  (a race screenshot of the track); never ship disc pictures. The add-on's *Preview pictures*
  field keeps the names through import and export; an export does not copy the files. See engine
  `docs/formats/track-file.md`.
- **Properties for a module:** a custom property `mod_<name>` (number or bool, never a
  string or array) on a pad Empty, a trigger Empty, a spline object or the scene; the module
  reads it with `prop!("<name>")`. Caps: 256 entities, 64 triggers, 1,024 properties.
- **Pads per race mode:** a weapon pad belongs to a set (the glb's `_OAG_PAD_SET`: offensive,
  defensive, `+4` for elimination; in Blender the weapon pad Empty's *Pad set*), and the manifest may
  say what each mode arms (the add-on's *Pads per race mode* panel): `[pads.eliminator]` with `weapon_sets = 12` (bits: 0 offensive, 1 defensive, 2 and
  3 their elimination twins) and/or `speed = false`. Modes: `time_trial`, `speed_lap`, `zone`,
  `single_race`, `eliminator`, `head_to_head`, `detonator`, `zone_battle`, `tournament` (else `single_race`'s).
  A pad's class also limits what it hands out, on every title: offensive is Rocket, Missile,
  Quake, Cannon, Plasma, Shuriken and Repulser; defensive is Turbo, Shield, Autopilot, Bomb,
  Mine, LeachBeam and Disruptor. A track that classes no pad hands out as its title does.
  In game a classed pad with no textured plate is yellow (offensive) or green (defensive).
  A pad of no set is always armed. A campaign event's own values win. A track with any `[pads]`
  table keeps its speed pads unless a `speed = false` says otherwise. A pad plate mesh names its
  pad with `oag_pad_index` so it hides with it: *Place Pad Plates* links each plate to its pad, and a
  plate of your own needs *Shows pad* set. Read the export's warnings (a deleted pad, an empty set).
  A module's `weapon_pad(i)` counts the armed pads
  only. Details: engine `docs/formats/track-file.md`, "Pads per race mode".
- **A long jump:** `air_seconds` in the manifest's `[track]` (the add-on's *Seconds in the air*), 1 to
  60, is how long a craft may stay in the air before it is put back. Left out, the game decides: 4 s,
  or 8 s in 2048. Set it only when a clean jump on your track outlasts that.
- **What the add-on has no control for yet:** surfaces that glow (`oag_glow`, 0 to 255), reflect
  (`oag_shine`, a texture row), slide (`oag_scroll`, `[u, v]` texture widths a second) or are water
  (`oag_water`, `true` or the units one wave tile spans, about 60 for a pool), as extras on the glb's
  art node; and under `[art]` in the manifest `[[art.camera]]` (`eye`, `aim`: trackside cameras for
  the finish and a wreck), `[art.screen]` (`mesh`: the art mesh that shows the running race),
  `[[art.effect]]` (`name`, `position`, `up`, optional `bursts` and `light`: a particle effect of the
  host title in the scenery) and `[[art.section]]` with `oag_section` on the meshes (what may be drawn
  from where, for a circuit too heavy to draw whole). Write them with a script after the export: an
  import and export in Blender drops them. All are optional and only change the picture.
  **Bursts: at most one may begin in any second**, or the file is refused (flashing light hurts some
  players). A screen mesh needs a texture that stands on its own: it shows where there is no live
  picture. Check a visibility table by driving every route and by the trackside cameras; a missing
  number is a hole in the scenery. Details: engine `docs/formats/track-file.md`, "Trackside cameras
  and a screen" and the two sections after it.
- **A fork (a pit lane, a shortcut):** more than one spline path joined by the scene's
  `oag_junctions` (JSON), as baked point-mesh splines with `oag_entry`/`oag_exit` (a Curve
  spline must be one closed loop). `checkpoint-circuit/checkpoint_circuit.py` builds one.
- **Collision that moves:** keyframe a floor or wall object (location, rotation) and parent its
  picture to it: one animation moves both, named after the keyframed object, whose *Motion*, *Start
  on* and *Start on value* count for both. Only ordinary floors and walls: a mag floor, reset
  surface, pad, trigger, the start or the line is refused by name, as is any point over 120 units a
  second, a loop that ends where it did not begin, `STEP` keys or an animated size. Per floor,
  *Takes craft along* (`oag_carries`, default on); per track, *Caught by a moving part*
  (`[track] trapped = "put_back"`, the default, or `"destroyed"`). While an `oag_on` animation runs
  another start is ignored; one that ends elsewhere than it began plays once. Slow a lift down at
  the top (at 30 units a second a dead stop throws a craft 10 units up), hang a wall on its open
  side so nobody gets under it, and have the line drivable at time zero. Opponents wait at a shut
  gate, or take an open arm of a fork if they are still 330 units before it; put a gate's trigger
  well before the gate, or they stand there for 20 seconds (the loader report warns). They do not
  ride lifts: keep their line off one. Example: `moving-parts/`.
- **Triggers:** an Empty `oag/triggers/<name>` with Box min/max; **Make trigger from mesh**
  makes one from each selected mesh's bounds. The module hears `TriggerEnter`/`TriggerExit`.
- **Effect preview and export:** **Preview effect** loads an effect TOML onto the active
  object as an editable Text and approximate particles; **Export effect** validates and writes it back.
- **Borrowing disc textures:** set the scene's **Runs on** (`track.host`) and mark a
  material's image with **Make Host Texture** (`oag_host_entry`, `oag_host_name`) or set the
  **Sky** form. Nothing from the disc is exported; the game reads it from the player's disc at race time.
  A host-borrowing track is for that title only (`titles` in the manifest too).
- Headless proof: `scripts/blender/roundtrip.py` (`loop`, `props`, `channels`, `effect`, `moving`) in the engine.
  `hillside/hillside.py` rebuilds Hillside in Blender, `checkpoint-circuit/checkpoint_circuit.py`
  Checkpoint Circuit (a forked spline, triggers made from meshes).

## This repository's rules

- **No game content.** Nothing extracted from a disc. A track borrows a texture or sky by name.
  Only exception: a screenshot of a mod in the running game.
- Git LFS for `*.glb`, `*.blend`, `*.png` (`git lfs install` once before cloning).
- One owner per mod folder: change only your own, `git pull --rebase` before pushing.
- Licence: MIT OR Apache-2.0, at your option (`LICENSE-MIT`, `LICENSE-APACHE`); a mod
  states its own in the manifest.
- Add a row to `README.md`'s table for a new mod.

## Where the truth lives (engine repository)

- `docs/architecture/wasm-extensions/README.md` (surface, commands, what is built), `hooks.md`
  (where each event is raised and each command lands), `determinism-and-state.md`
- `docs/tools/mods.md` (manifest, search path, packaging, MODS page)
- `docs/formats/track-file.md`, `docs/formats/mod-effect.md`, `docs/formats/custom-campaign.md`,
  `docs/tools/blender.md`
- Code: `crates/ext-abi` (layout, commands, caps), `crates/ext` (SDK), `crates/modhost`
  (limits, faults), `crates/mod` (manifest); schemas in `schemas/v1/`.

## Keeping this skill current

Any change to the ABI (`oag-ext-abi`), the SDK (`oag-ext`), `oag-mod.toml`, the effect,
track or string formats, or how a mod is built, tested or run must update this file in the
same change. The engine's `CLAUDE.md` says the same.

## A mod's own settings reach the guest: `Observation::option`

A `choice` row on a mod page whose `setting` is `mod.<id>.<key>` and whose `values` are literal
(`menu.toml`) is read by the guest as `obs.option(n)`: the index of the player's pick in that row's
`values`, `n` the row's place among the mod's own choice rows in file order (first 4 rows). Nothing
saved takes the row's `default`; a value the list lacks is 0. A row declares `scope = "sim"` (the
default) or `scope = "view"`. **`sim`**: the pick reaches the simulation tick and is part of the race's
identity (state hash and replay; in a LAN or player-hosted room the race takes the host's pick). **`view`** (a view quality, a
tint): the simulation call always reads the row's `default`, only a second outputs-only call reads this
device's pick, and it is no part of the identity. In that second call only the drawn commands
(`fire_effect`, `fire_mod_effect`, `fire_mod_effect_at`, `screen_fill`, `fov_offset`, `draw_beam`, `set_shader_param`,
`portal_view`, `raise_warning`, the `hud_*` and `pickup_look` ones) count; everything else, the state you write and a
trap included, is dropped, so a view pick cannot steer a command that acts on the race. Do not
read a `view` row to decide anything the rules need. Docs: `hooks.md`, "Picks: sim and view". In `oag_ext::test::Race`
use `.with_options([..])`. A row needs its `string_id` and English text in `strings/english.toml`.
`oag.slipstream` (official mods) is the example: QUALITY low/medium/high picks `portal_view`'s update
(none, `Once`, `Continuous`) and tells its shader through `set_shader_param`.

