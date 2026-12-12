//! Gusts: every two seconds each craft rolls for a headwind, one chance in four; a gust
//! takes between 10 and 30 percent of its thrust for a second.
//!
//! The example of a module that draws random numbers. The host keeps one stream per
//! module, seeded from the race seed and this mod's id, with the module's state, so a
//! replay or a rollback draws the same gusts. **The order of the draws is behaviour**:
//! slots roll in slot order, `chance` first and `random_below` only for a gust. Reordering
//! them, or rolling for a craft that was not rolled before, plays a different race and is a
//! new version of the mod. Rolls use `random_below`, never `random() % n`, which favours
//! the low values.
#![cfg_attr(not(test), no_std)]

use oag_ext::{Extension, Observation, Reply, Slot, chance, log, random_below};

/// Ticks between two rolls of a craft: 2 s at the engine's 60 Hz tick.
const ROLL_EVERY: u16 = 120;
/// How long a gust lasts: 1 s.
const GUST_TICKS: u16 = 60;
/// Chance of a gust at each roll.
const GUST_CHANCE: f32 = 0.25;
/// The thrust a gust leaves, in percent: 70 to 90.
const LEAST_PERCENT: u32 = 70;
const PERCENT_STEPS: u32 = 21;
const SLOTS: usize = 8;

oag_ext::blob! {
    /// Per grid slot: ticks to the next roll, ticks of gust left and the thrust it leaves.
    pub struct Wind {
        pub next_roll: [u16; SLOTS],
        pub left: [u16; SLOTS],
        pub percent: [u8; SLOTS],
    }
}

pub struct Gusts;

impl Extension for Gusts {
    type State = Wind;

    fn tick(obs: &Observation<'_>, state: &mut Wind, reply: &mut Reply<'_>) {
        for index in 0..SLOTS {
            let Some(craft) = Slot::new(index).and_then(|slot| obs.craft(slot)) else {
                continue;
            };
            if state.next_roll[index] == 0 {
                state.next_roll[index] = ROLL_EVERY;
                if chance(GUST_CHANCE) {
                    state.left[index] = GUST_TICKS;
                    state.percent[index] = (LEAST_PERCENT + random_below(PERCENT_STEPS)) as u8;
                    // Seen only in a debug build (or with `OAG_MOD_LOG=1`); the call has no
                    // result, so the race plays the same with or without it.
                    log::debug("a gust started");
                }
            }
            state.next_roll[index] -= 1;
            if state.left[index] > 0 {
                state.left[index] -= 1;
                // Refused only past 64 commands; eight slots send at most eight.
                let _ = reply.scale_thrust(&craft, f32::from(state.percent[index]) / 100.0);
            }
        }
    }
}

oag_ext::export!(Gusts);

#[cfg(test)]
mod tests {
    use oag_ext::Command;
    use oag_ext::test::{CraftRecord, Race};

    use super::*;

    fn gusts(seed: u64, ticks: usize) -> Vec<Vec<Command>> {
        let slot = Slot::new(1).unwrap();
        let racer = CraftRecord {
            racing: true,
            ..CraftRecord::default()
        };
        let mut race = Race::<Gusts>::new().with_craft(slot, racer).with_seed(seed);
        (0..ticks).map(|_| race.tick()).collect()
    }

    #[test]
    fn a_gust_takes_between_seventy_and_ninety_percent_for_a_second_and_the_seed_decides_it() {
        let _ = oag_ext::test::take_logged();
        let run = gusts(3, 2_400);
        let logged = oag_ext::test::take_logged();
        assert!(!logged.is_empty());
        assert!(logged.iter().all(|(level, text)| *level == 4 && text == "a gust started"));
        let windy: Vec<_> = run.iter().filter(|commands| !commands.is_empty()).collect();
        assert!(!windy.is_empty(), "in twenty rolls at one in four, some gust");
        for commands in &windy {
            let [Command::ScaleThrust { factor, .. }] = commands.as_slice() else {
                panic!("one command a tick");
            };
            assert!((0.70..=0.90).contains(factor), "{factor}");
        }
        assert_eq!(windy.len() % usize::from(GUST_TICKS), 0, "whole seconds");
        assert_eq!(run, gusts(3, 2_400), "the same seed, the same gusts");
        assert_ne!(run, gusts(4, 2_400), "another seed, other gusts");
    }
}
