//! Milestones: a banner at the top of a person's HUD for two seconds when the race goes, a
//! lap is completed, the craft finishes, is destroyed or is put back on the circuit.
//!
//! The example of the lifecycle events. The host raises each where the race decides it and
//! delivers it at the first call after (the start at the call of the tick that releases the
//! thrust), so a replay and a rollback show the same banner on the same tick. The banner
//! lives in the state blob, which the host owns, hashes and rolls back.
#![cfg_attr(not(test), no_std)]

use core::fmt::Write;

use oag_ext::{Anchor, Event, Extension, HudPlace, Observation, Reply, Rgba, Slot};

/// How long a banner stays: 2 s at the engine's 60 Hz tick.
const BANNER_TICKS: u16 = 120;
const SLOTS: usize = 8;
const WHITE: Rgba = Rgba::new(0xFF, 0xFF, 0xFF, 0xFF);
const RED: Rgba = Rgba::new(0xFF, 0x30, 0x30, 0xFF);
const CYAN: Rgba = Rgba::new(0x40, 0xE0, 0xFF, 0xFF);

/// What a banner says, as the blob stores it.
const NONE: u8 = 0;
const GO: u8 = 1;
const LAP: u8 = 2;
const FINISHED: u8 = 3;
const DESTROYED: u8 = 4;
const BACK: u8 = 5;

oag_ext::blob! {
    /// Per grid slot: the banner (a code above), its number (the lap, the place) and the
    /// ticks it has left.
    pub struct Banners {
        pub kind: [u8; SLOTS],
        pub number: [u8; SLOTS],
        pub left: [u16; SLOTS],
    }
}

pub struct Milestones;

/// A fixed buffer for a banner's line: the SDK's text is a `&str`, and a guest has no heap.
struct Line {
    bytes: [u8; 24],
    len: usize,
}

impl Write for Line {
    fn write_str(&mut self, text: &str) -> core::fmt::Result {
        let end = self.len + text.len();
        self.bytes
            .get_mut(self.len..end)
            .ok_or(core::fmt::Error)?
            .copy_from_slice(text.as_bytes());
        self.len = end;
        Ok(())
    }
}

impl Line {
    fn as_str(&self) -> &str {
        core::str::from_utf8(&self.bytes[..self.len]).unwrap_or("")
    }
}

fn banner(state: &mut Banners, slot: Slot, kind: u8, number: u16) {
    let at = slot.index();
    if at < SLOTS {
        state.kind[at] = kind;
        state.number[at] = number.min(255) as u8;
        state.left[at] = BANNER_TICKS;
    }
}

impl Extension for Milestones {
    type State = Banners;

    fn tick(obs: &Observation<'_>, state: &mut Banners, reply: &mut Reply<'_>) {
        for event in obs.events() {
            match event {
                Event::RaceStart { slot } => banner(state, slot, GO, 0),
                Event::LapComplete { slot, lap } => banner(state, slot, LAP, lap),
                Event::Finish { slot, place } => banner(state, slot, FINISHED, place),
                Event::Destroyed { slot } => banner(state, slot, DESTROYED, 0),
                Event::PutBack { slot } => banner(state, slot, BACK, 0),
                _ => {}
            }
        }
        for index in 0..SLOTS {
            if state.left[index] == 0 {
                continue;
            }
            state.left[index] -= 1;
            let kind = state.kind[index];
            if state.left[index] == 0 {
                state.kind[index] = NONE;
            }
            let Some(craft) = Slot::new(index).and_then(|slot| obs.craft(slot)) else {
                continue;
            };
            if !craft.is_person() {
                continue;
            }
            let mut line = Line {
                bytes: [0; 24],
                len: 0,
            };
            let number = u32::from(state.number[index]);
            let colour = match kind {
                GO => {
                    let _ = write!(line, "GO");
                    CYAN
                }
                LAP => {
                    let _ = write!(line, "LAP {number} DONE");
                    WHITE
                }
                FINISHED => {
                    let _ = write!(line, "FINISHED P{number}");
                    CYAN
                }
                DESTROYED => {
                    let _ = write!(line, "DESTROYED");
                    RED
                }
                BACK => {
                    let _ = write!(line, "BACK ON TRACK");
                    WHITE
                }
                _ => continue,
            };
            let place = HudPlace {
                anchor: Anchor::Top,
                quarters: 6,
                x: 0,
                y: 110,
            };
            // Refused only past the craft's 32 HUD items; one is sent.
            let _ = reply.hud_text(&craft, place, colour, line.as_str());
        }
    }
}

oag_ext::export!(Milestones);

#[cfg(test)]
mod tests {
    use oag_ext::Command;
    use oag_ext::test::{CraftRecord, Race};

    use super::*;

    fn person() -> CraftRecord {
        CraftRecord {
            racing: true,
            person: true,
            ..CraftRecord::default()
        }
    }

    fn lines(commands: &[Command]) -> usize {
        commands
            .iter()
            .filter(|c| matches!(c, Command::HudText { .. }))
            .count()
    }

    #[test]
    fn each_milestone_shows_a_banner_for_two_seconds_on_a_person_only() {
        let (me, rival) = (Slot::new(0).unwrap(), Slot::new(1).unwrap());
        let mut race = Race::<Milestones>::new()
            .with_craft(me, person())
            .with_craft(
                rival,
                CraftRecord {
                    racing: true,
                    ..CraftRecord::default()
                },
            );
        assert_eq!(lines(&race.tick()), 0, "nothing before a milestone");
        for event in [
            Event::RaceStart { slot: me },
            Event::LapComplete { slot: me, lap: 2 },
            Event::Finish { slot: me, place: 1 },
            Event::Destroyed { slot: me },
            Event::PutBack { slot: me },
            Event::LapComplete {
                slot: rival,
                lap: 1,
            },
        ] {
            race.event(event);
        }
        // The latest of the same call wins the slot's one banner; the AI craft gets none.
        let first = race.tick();
        assert_eq!(lines(&first), 1);
        for _ in 1..BANNER_TICKS {
            assert_eq!(lines(&race.tick()), 1);
        }
        assert_eq!(lines(&race.tick()), 0, "gone after two seconds");
    }
}
