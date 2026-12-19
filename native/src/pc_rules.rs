//! Transcriptions of the named scalar exports in v1.0.3 granny_seed_graph.dll.
//! These are gameplay decisions, not a replacement for Unity physics or navigation.
//! Field names and enum codes come from plugin-bindings; see the original Windows
//! results in docs/pc-reference/gameplay/pc-cases.json.
#[repr(i32)]
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Pickup {
    None,
    Replace,
    Equip,
}
pub fn pickup(found: bool, hand_object: bool) -> Pickup {
    if !found {
        Pickup::None
    } else if hand_object {
        Pickup::Equip
    } else {
        Pickup::Replace
    }
}
#[repr(i32)]
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum DropItem {
    None,
    HideOnly,
    Spawn,
}
pub fn drop_item(active: bool, prefab: bool, point: bool) -> DropItem {
    if !active {
        DropItem::None
    } else if prefab && point {
        DropItem::Spawn
    } else {
        DropItem::HideOnly
    }
}
#[repr(i32)]
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Exit {
    NeedKey,
    Locked,
    Escape,
}
pub fn exit(master_key: bool, door_free: bool) -> Exit {
    if !master_key {
        Exit::NeedKey
    } else if door_free {
        Exit::Escape
    } else {
        Exit::Locked
    }
}
pub fn can_act(falling: bool, landing: bool, jumping: bool, captured: bool) -> bool {
    !(falling || landing || jumping || captured)
}
pub fn latch_noise(latched: bool, enemy_inside: bool) -> bool {
    !latched && !enemy_inside
}
pub fn timer_action(bed: bool, stopped: bool, red: bool) -> i32 {
    if !bed && !stopped {
        1
    } else if stopped && !red {
        2
    } else {
        0
    }
}
// Packed speed pair returned by mobile_speeds_v1; mobile_gait_v1 selects one
// (and returns the separate 1.0/0.7 bob value, not a second speed multiplier).
pub fn gait(slow: bool, crouched: bool, blocked: bool) -> (f32, f32) {
    let speeds = if slow { [1., 0.3] } else { [6., 2.8] };
    (
        if blocked {
            0.
        } else {
            speeds[usize::from(crouched)]
        },
        if crouched { 0.7 } else { 1. },
    )
}
// granny_mobile_push_v1: downwards contacts do not kick their support.
pub fn push(direction: [f32; 3]) -> [f32; 3] {
    if direction[1] < -0.2 {
        [0.; 3]
    } else {
        [3.6 * direction[0], 0., 3.6 * direction[2]]
    }
}
pub fn strafe(x: f32, z: f32, speed: f32) -> [f32; 2] {
    let len = x.hypot(z).max(1.);
    [x / len * speed, z / len * speed]
}
pub fn look(pitch: f32, dx: f32, dy: f32, gain: f32, min: f32, max: f32) -> (f32, f32) {
    (dx * gain, (pitch - dy * gain).clamp(min, max))
}
// enemy_vision_chase: seconds since last sighting. Losing the ray for one frame
// doesn't end the chase; regaining it resets the PC grace timer to zero.
pub fn chase(visible: bool, time: f32, limit: f32, dt: f32) -> (i32, f32) {
    if visible {
        (1, 0.)
    } else if time + dt >= limit {
        (2, 0.)
    } else {
        (0, time + dt)
    }
}
// HandlePuzzles.Update (0x380520): padlock, front wire, basement wire,
// code, battery, extreme switch, in that bit order. Every mode needs two nails.
// Captured on Windows for all 64 bit combinations, not inferred from lock art.
pub fn required_locks(extra: bool, version: usize, difficulty: usize) -> u32 {
    let mode = if version < 3 {
        1
    } else if extra {
        3
    } else {
        difficulty.min(3)
    };
    [7, 15, 31, 63][mode]
}
pub fn advance_day(day: u32, extra: bool) -> (u32, bool) {
    let final_day = if extra { 6 } else { 5 };
    if day == final_day {
        (day, true)
    } else {
        (day + 1, false)
    }
}
pub fn enemy_speeds(difficulty: usize) -> (f32, f32) {
    [
        (1.25, 2.5),
        (1.9, 3.8),
        (2.5, 5.),
        (4.25, 8.5),
        (5., 12.),
        (5.6, 14.),
    ][difficulty.min(5)]
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn original_front_door_modes() {
        let j: serde_json::Value = serde_json::from_str(include_str!(
            "../../docs/pc-reference/gameplay/pc-level-cases.json"
        ))
        .unwrap();
        let mut count = 0;
        for (k, p) in j["profiles"].as_object().unwrap() {
            let v: Vec<usize> = k.split('/').map(|x| x.parse().unwrap()).collect();
            let want = j["required_lock_bits"][p["mode"].as_u64().unwrap() as usize]
                .as_u64()
                .unwrap() as u32;
            assert_eq!(required_locks(v[0] == 1, v[1], v[2]), want, "PC setup {k}");
            count += 1
        }
        assert_eq!(count, 108);
        assert_eq!(advance_day(4, false), (5, false));
        assert_eq!(advance_day(5, false), (5, true));
    }
    #[test]
    fn every_original_boolean_case() {
        let data: serde_json::Value = serde_json::from_str(include_str!(
            "../../docs/pc-reference/gameplay/pc-cases.json"
        ))
        .unwrap();
        for (n, v) in data["outputs"].as_object().unwrap() {
            let cases = v.as_array().unwrap();
            for (i, want) in cases.iter().enumerate() {
                let b = |x: usize| (i & (cases.len() >> (x + 1))) != 0usize;
                let result = match n.as_str() {
                    "granny_inventory_pickup_v1" => pickup(b(0), b(1)) as i32,
                    "granny_inventory_drop_v1" => drop_item(b(0), b(1), b(2)) as i32,
                    "granny_pick_ray_exit_v1" => exit(b(0), b(1)) as i32,
                    "granny_pick_ray_can_act_v1" => can_act(b(0), b(1), b(2), b(3)) as i32,
                    "granny_door_ray_latch_noise_v1" => latch_noise(b(0), b(1)) as i32,
                    "granny_player_timer_action_v1" => timer_action(b(0), b(1), b(2)),
                    _ => panic!("unverified {n}"),
                };
                assert_eq!(result as i64, want.as_i64().unwrap(), "{n} case {i}")
            }
        }
    }
    #[test]
    fn analogue_motion_and_vision() {
        assert_eq!(gait(false, true, false), (2.8, 0.7));
        assert_eq!(strafe(0.5, 0., 6.), [3., 0.]);
        let d = strafe(1., 1., 6.);
        assert!((d[0].hypot(d[1]) - 6.).abs() < 1e-5);
        assert_eq!(look(89., 2., -2., 4., -90., 90.), (8., 90.));
        assert_eq!(chase(true, 3., 4., 0.01), (1, 0.));
        assert_eq!(chase(false, 3.5, 4., 0.25), (0, 3.75));
        assert_eq!(chase(false, 3.75, 4., 0.25), (2, 0.));
    }
}
