//! Rival cue: one line at the top of a person's HUD naming the nearest craft's side and trend.
//!
//! The example of the pose section: each craft's world position, heading and velocity as the
//! simulation held them at the end of the tick before the call. "Ahead" is the offset's
//! component along the person's own forward axis; "gaining" is the offset shrinking, read off
//! the relative velocity. Squared distances and dot products only: a guest has no `sqrt`. A
//! trend must hold for [`DEBOUNCE`] calls before the word changes, kept in the state blob.
#![cfg_attr(not(test), no_std)]

use oag_ext::{Anchor, Craft, Extension, HudPlace, Observation, Reply, Rgba, Slot};

const SLOTS: usize = 8;
/// Calls a new reading must hold before it replaces the shown one: a tenth of a second.
const DEBOUNCE: u8 = 6;
const WHITE: Rgba = Rgba::new(0xFF, 0xFF, 0xFF, 0xFF);
const AMBER: Rgba = Rgba::new(0xFF, 0xC0, 0x30, 0xFF);

/// What a reading says, as the blob stores it.
const CLEAR: u8 = 0;
const GAINING: u8 = 1;
const FALLING_BACK: u8 = 2;
const ON_YOUR_TAIL: u8 = 3;

oag_ext::blob! {
    /// Per grid slot: the verdict shown, the one being read and how long it has held.
    pub struct Cues {
        pub shown: [u8; SLOTS],
        pub reading: [u8; SLOTS],
        pub held: [u8; SLOTS],
    }
}

pub struct RivalCue;

fn dot(a: [f32; 3], b: [f32; 3]) -> f32 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

fn minus(a: [f32; 3], b: [f32; 3]) -> [f32; 3] {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}

/// The verdict on the nearest other racing craft, as `me` sees it.
fn read(obs: &Observation<'_>, me: &Craft<'_>) -> u8 {
    let mut nearest: Option<(f32, [f32; 3], [f32; 3])> = None;
    for other in obs.crafts() {
        if other.slot() == me.slot() || !other.is_racing() {
            continue;
        }
        let offset = minus(other.position(), me.position());
        let gap = dot(offset, offset);
        if nearest.is_none_or(|(best, _, _)| gap < best) {
            nearest = Some((gap, offset, minus(other.velocity(), me.velocity())));
        }
    }
    let Some((_, offset, relative)) = nearest else {
        return CLEAR;
    };
    let closing = dot(offset, relative) < 0.0;
    match (dot(offset, me.forward()) > 0.0, closing) {
        (true, true) => GAINING,
        (true, false) => FALLING_BACK,
        (false, true) => ON_YOUR_TAIL,
        (false, false) => CLEAR,
    }
}

impl Extension for RivalCue {
    type State = Cues;

    fn tick(obs: &Observation<'_>, state: &mut Cues, reply: &mut Reply<'_>) {
        for index in 0..SLOTS {
            let Some(craft) = Slot::new(index).and_then(|slot| obs.craft(slot)) else {
                continue;
            };
            if !craft.is_person() || !craft.is_racing() {
                continue;
            }
            let now = read(obs, &craft);
            if now == state.reading[index] {
                state.held[index] = state.held[index].saturating_add(1);
            } else {
                state.reading[index] = now;
                state.held[index] = 1;
            }
            if state.held[index] >= DEBOUNCE {
                state.shown[index] = now;
            }
            let (text, colour) = match state.shown[index] {
                GAINING => ("GAINING", WHITE),
                FALLING_BACK => ("FALLING BACK", WHITE),
                ON_YOUR_TAIL => ("ON YOUR TAIL", AMBER),
                _ => continue,
            };
            let place = HudPlace {
                anchor: Anchor::Top,
                quarters: 6,
                x: 0,
                y: 140,
            };
            // Refused only past the craft's 32 HUD items; one is sent.
            let _ = reply.hud_text(&craft, place, colour, text);
        }
    }
}

oag_ext::export!(RivalCue);

#[cfg(test)]
mod tests {
    use oag_ext::Command;
    use oag_ext::Pose;
    use oag_ext::test::{CraftRecord, Race};

    use super::*;

    fn person() -> CraftRecord {
        CraftRecord {
            racing: true,
            person: true,
            ..CraftRecord::default()
        }
    }

    fn racing() -> CraftRecord {
        CraftRecord {
            racing: true,
            ..CraftRecord::default()
        }
    }

    /// Flying along +z, the rival `ahead` units in front (negative: behind) at `speed`.
    fn race(ahead: f32, mine: f32, theirs: f32) -> Race<RivalCue> {
        let (me, rival) = (Slot::new(0).unwrap(), Slot::new(1).unwrap());
        let pose = |z, v| Pose {
            position: [0.0, 0.0, z],
            forward: [0.0, 0.0, 1.0],
            up: [0.0, 1.0, 0.0],
            velocity: [0.0, 0.0, v],
        };
        Race::<RivalCue>::new()
            .with_craft(me, person())
            .with_craft(rival, racing())
            .with_pose(me, pose(0.0, mine))
            .with_pose(rival, pose(ahead, theirs))
    }

    fn said(commands: &[Command]) -> Vec<&str> {
        commands
            .iter()
            .filter_map(|c| match c {
                Command::HudText { text, .. } => Some(text.as_str()),
                _ => None,
            })
            .collect()
    }

    fn after_debounce(mut race: Race<RivalCue>) -> Vec<String> {
        let mut last = Vec::new();
        for _ in 0..DEBOUNCE {
            last = said(&race.tick()).into_iter().map(str::to_owned).collect();
        }
        last
    }

    #[test]
    fn each_side_and_trend_reads_off_position_heading_and_velocity() {
        assert_eq!(after_debounce(race(50.0, 100.0, 80.0)), ["GAINING"]);
        assert_eq!(after_debounce(race(50.0, 80.0, 100.0)), ["FALLING BACK"]);
        assert_eq!(after_debounce(race(-50.0, 80.0, 100.0)), ["ON YOUR TAIL"]);
        assert!(after_debounce(race(-50.0, 100.0, 80.0)).is_empty());
    }

    #[test]
    fn a_reading_must_hold_before_the_word_appears() {
        let mut race = race(50.0, 100.0, 80.0);
        for _ in 1..DEBOUNCE {
            assert!(said(&race.tick()).is_empty());
        }
        assert_eq!(said(&race.tick()), ["GAINING"]);
    }
}
