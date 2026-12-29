use oag_ext::test::{CraftRecord, Race, TrackRecord};
use oag_ext::{Command, Slot, prop_key};

use super::*;

const SWITCH: u16 = 1;

/// The orders sent when the craft in `place` drives over trigger `trigger`: the yard's way out is
/// trigger 0, the switch 1, as the host sorts the file's.
fn orders(place: u8, trigger: u16) -> usize {
    let slot = Slot::new(2).unwrap();
    let track = TrackRecord {
        triggers: vec![vec![], vec![(prop_key("switch"), 1.0)]],
        ..TrackRecord::default()
    };
    let craft = CraftRecord {
        racing: true,
        ..CraftRecord::default()
    };
    let mut race = Race::<Switchyard>::new()
        .with_craft(slot, craft)
        .with_course(8000.0, slot, Some(100.0), place)
        .with_track(&track);
    race.event(Event::TriggerEnter { slot, trigger });
    let sent = race.tick();
    assert!(race.tick().is_empty(), "once a crossing");
    let shut = oag_ext::channel!("oag.switchyard/yard-shut");
    (sent.iter())
        .filter(|command| matches!(command, Command::Emit { channel, .. } if *channel == shut))
        .count()
}

#[test]
fn the_switch_does_nothing_for_whoever_leads() {
    assert_eq!(orders(1, SWITCH), 1);
    assert_eq!(orders(2, SWITCH), 0);
    assert_eq!(orders(8, SWITCH), 0);
    assert_eq!(orders(1, 0), 0, "the way out is no switch");
}
