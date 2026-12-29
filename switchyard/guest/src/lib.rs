//! Switchyard: a module that drives a gate of its track.
//!
//! The track opens and shuts its gates by itself (`tracks/switchyard.track.toml`: by lap, by the
//! clock, by a trigger). This module adds the one rule a track file cannot say, because it asks
//! about the race: the switch before the yard does nothing for whoever is in the lead. The
//! trigger `mod_switch = 1` opens the gate; where the craft on it is first, the module sends
//! `oag.switchyard/yard-shut` on the next tick, and the gate turns round where it is.
//!
//! It keeps no state: the gate's own is the race's, which rewinds it and sends it to every machine.
#![cfg_attr(not(test), no_std)]

use oag_ext::{Blob, Event, Extension, Observation, Reply};

/// Nothing to remember.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Nothing;

impl Blob for Nothing {
    const BYTES: usize = 0;

    fn from_bytes(_: &[u8]) -> Self {
        Self
    }

    fn to_bytes(&self, _: &mut [u8]) {}
}

pub struct Switchyard;

impl Extension for Switchyard {
    type State = Nothing;

    fn tick(obs: &Observation<'_>, _: &mut Nothing, reply: &mut Reply<'_>) {
        for event in obs.events() {
            let Event::TriggerEnter { slot, trigger } = event else {
                continue;
            };
            let is_switch = (obs.track().trigger(trigger))
                .and_then(|entity| entity.prop(oag_ext::prop!("switch")))
                .is_some();
            if let Some(craft) = obs.craft(slot)
                && is_switch
                && craft.place() == 1
            {
                let _ = reply.emit(&craft, oag_ext::channel!("oag.switchyard/yard-shut"), 1.0);
            }
        }
    }
}

oag_ext::export!(Switchyard);

#[cfg(test)]
mod tests;
