//! Host-only regression for the handset fixture. The disposable child can
//! request integer screen contacts and elapsed ticks, NOT poses or outcomes.
//! Every action goes via the same HudInput hit tests as the NativeActivity.
use super::super::*;
use crate::{
    controls::{Board, Command, HudInput, HudLayout, Phase},
    layout::Rect,
};
use serde_json::json;
use std::{
    io::{BufRead, BufReader, Write},
    path::Path,
    process::{ChildStdin, Command as Process, Stdio},
};

#[derive(Deserialize)]
struct Frame {
    contacts: Vec<(String, u16, u16)>,
    ticks: u16,
}
fn report(g: &Game, pipe: &mut ChildStdin) {
    let go = |i: Option<usize>| i.map_or(0, |i| g.level.stage.props[i].go);
    let q = |x: f32, n: f32| (x * n).round() / n;
    let [x, y, z] = g.feet.map(|v| q(v, 1000.));
    let state = json!({
        "x":x, "y":y, "z":z, "yaw":q(g.yaw,10000.), "pitch":q(g.pitch,10000.),
        "crouch":g.crouched, "grip":go(g.held), "target":go(g.target), "locks":g.run.locks,
        "phase":format!("{:?}",g.run.phase), "loaded":g.charged(),
    });
    writeln!(pipe, "{state}").unwrap();
    pipe.flush().unwrap();
}

// Where the signed walk fell, z=-25.16 was on the upper floor but
// z=-25.464 was over the lower flight. Check the fixture against the real
// collider, not just its waypoint heights. Never compensate in Game::floor.
#[test]
#[ignore = "requires the staged PC level and the handset fixture"]
fn staged_handset_old_cellar_landing() {
    #[derive(Deserialize)]
    struct Step {
        #[serde(default)]
        via: Vec<V>,
    }
    let fixture = Path::new(env!("CARGO_MANIFEST_DIR")).join("../tests/preset_4_walk.ndjson");
    let g = super::super::level_tests::load();
    let mut crossed = [false; 2];
    let (x, y) = (0.983, 17.425);
    for (i, line) in std::fs::read_to_string(fixture)
        .unwrap()
        .lines()
        .enumerate()
    {
        let step: Step = serde_json::from_str(line).unwrap();
        for leg in step.via.windows(2) {
            let (a, b) = (leg[0], leg[1]);
            if (a[1] - y).abs() > 0.02 || (b[1] - y).abs() > 0.02 || (a[0] < x) == (b[0] < x) {
                continue;
            }
            let z = a[2] + (b[2] - a[2]) * ((x - a[0]) / (b[0] - a[0]));
            if !(-26.0..-22.0).contains(&z) {
                continue;
            }
            crossed[usize::from(a[0] < x)] = true;
            for dz in [-0.31, 0.0, 0.31] {
                assert!(
                    g.floor([x, y + 0.2, z + dz], 0., 0.4)
                        .is_some_and(|h| (h - y).abs() < 0.03),
                    "step {} crosses too close to the old cellar stairwell: z={z}",
                    i + 1
                );
            }
        }
    }
    assert_eq!(
        crossed,
        [true, true],
        "expected both directions across the landing"
    );
}

#[test]
#[ignore = "requires the staged PC level, Python 3 and the handset fixture"]
fn staged_pixel_pad_escape() {
    rehearse("preset_4_walk.ndjson", 4, (Outcome::Escaped, 15, 2, 4311));
}

#[test]
#[ignore = "requires the staged PC level, Python 3 and the handset fixture"]
fn staged_pixel_pad_attic() {
    rehearse("preset_5_attic.ndjson", 5, (Outcome::Playing, 6, 0, 4420));
}

fn rehearse(fixture: &str, preset: usize, expected: (Outcome, u32, u8, u32)) {
    let script = Path::new(env!("CARGO_MANIFEST_DIR")).join("../tests/handset_rehearsal.py");
    for cadence in ["3", "7", "varied"] {
        let mut g = super::super::level_tests::load();
        g.begin(RunConfig {
            preset: preset - 1,
            difficulty: 1,
            granny: false,
            ..Default::default()
        });
        let board = Board {
            rect: Rect(12., 12., 936., 489.),
            unit: 0.5,
        };
        let layout = HudLayout::default();
        let mut hud = HudInput::default();
        hud.in_house = true;
        let mut child = Process::new("python3")
            .arg(&script)
            .arg(cadence)
            .arg(fixture)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        let mut pipe = child.stdin.take().unwrap();
        report(&g, &mut pipe);
        for (frame, line) in BufReader::new(child.stdout.take().unwrap())
            .lines()
            .enumerate()
        {
            let Frame { contacts, ticks } = serde_json::from_str(&line.unwrap()).unwrap();
            let old_stick = hud.movement;
            for (phase, x, y) in contacts {
                assert!(x < 960 && y < 540);
                let phase = match phase.as_str() {
                    "down" => Phase::Down,
                    "move" => Phase::Move,
                    "up" => Phase::Up,
                    _ => panic!("not a screen contact"),
                };
                hud.visible_buttons = Button::ALL
                    .into_iter()
                    .filter(|&b| g.shows(b))
                    .fold(0, |m, b| m | (1 << b as u32));
                match hud.contact(&layout, board, phase, 0, x.into(), y.into()) {
                    Some(Command::Look(d)) if g.run.playing() => g.look(d, 1.),
                    Some(Command::Button(b, true)) => g.press(b),
                    Some(Command::Pause) => panic!("touched Pause during the walk"),
                    _ => {}
                }
            }
            if cadence == "varied" && ticks > 0 {
                // Display callbacks are not integral multiples of 1/60. The
                // Android renderer subdivides each elapsed interval. Include
                // a substep of old-stick travel before the new sample arrives.
                let dt = f32::from(ticks) / 60.;
                let h = [1. / 66., 1. / 80., 1. / 72., 1. / 62.][frame % 4];
                let n = (dt / h).ceil() as usize;
                for k in 0..n {
                    g.step(dt / n as f32, if k == 0 { old_stick } else { hud.movement });
                }
            } else {
                for _ in 0..ticks {
                    g.step(1. / 60., hud.movement);
                }
            }
            report(&g, &mut pipe);
        }
        drop(pipe);
        assert!(
            child.wait().unwrap().success(),
            "handset rehearsal at {cadence} ticks"
        );
        assert_eq!(g.run.day, 1);
        assert_eq!(
            (
                g.run.phase,
                g.run.locks,
                g.run.plank,
                g.level.stage.props[g.held.unwrap()].go
            ),
            expected
        );
    }
}
