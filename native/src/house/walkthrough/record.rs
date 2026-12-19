//! Opt-in host-only recording. The Android app does not link this module.
//! Record headings as points on the real surface and simplify only the walk
//! between buttons; do not serialize game saves, poses to inject, or outcomes to set.
use super::*;
use serde_json::{json, Value};
use std::{fs::File, io::Write, ops::Deref};

pub(super) struct Player {
    game: Game,
    trace: Option<Trace>,
}
impl Deref for Player {
    type Target = Game;
    fn deref(&self) -> &Game {
        &self.game
    }
}
struct Trace {
    out: File,
    walk: Vec<V>,
    previous: Option<Value>,
    idle: f32,
}
fn round(x: f32) -> f64 {
    f64::from((x * 1000.).round()) / 1000.
}
fn simplify(path: &[V], out: &mut Vec<[f64; 3]>) {
    let Some(&end) = path.last() else { return };
    let d = sub(end, path[0]);
    let d2 = dot(d, d).max(1e-12);
    let far = path
        .iter()
        .enumerate()
        .skip(1)
        .take(path.len().saturating_sub(2))
        .map(|(i, &p)| {
            let v = sub(p, path[0]);
            let gap = sub(v, scale(d, (dot(v, d) / d2).clamp(0., 1.)));
            (i, dot(gap, gap))
        })
        .max_by(|a, b| a.1.total_cmp(&b.1));
    if let Some((i, _)) = far.filter(|s| s.1 > 0.032 * 0.032) {
        simplify(&path[..=i], out);
        simplify(&path[i..], out)
    } else {
        out.push(end.map(round));
    }
}
// Choose a ray in the interior of the visible patch. Grazing an edge worked
// for a floating-point mouse in the host walk but not a pixel-quantized drag.
fn face(g: &Game, i: usize, adjust: bool) -> [f64; 3] {
    let eye = g.eye();
    let reach = g.level.stage.player.reach;
    let hit = |dir| {
        g.ray(eye, dir, reach, |t, _| {
            t.layers & g.level.stage.player.pick_mask != 0
        })
    };
    let mut dir = g.forward();
    if adjust {
        let f = |x: i32, y: i32| {
            let (s, c) = (g.yaw + x as f32 * 0.004).sin_cos();
            let (a, b) = (g.pitch + y as f32 * 0.004).sin_cos();
            [s * b, a, c * b]
        };
        let mut visible = HashSet::new();
        for x in -32..=32 {
            for y in -32..=32 {
                if g.pick(eye, f(x, y), reach - 0.025) == Some(i) {
                    visible.insert((x, y));
                }
            }
        }
        while let Some(&(x, y)) = visible.iter().min_by_key(|&&(x, y)| (x * x + y * y, x, y)) {
            dir = f(x, y);
            visible = visible
                .iter()
                .copied()
                .filter(|&(x, y)| {
                    [(-1, 0), (0, 1), (1, 0), (0, -1)]
                        .iter()
                        .all(|&(a, b)| visible.contains(&(x + a, y + b)))
                })
                .collect();
        }
    }
    let distance = hit(dir).filter(|h| h.1 == i).map_or_else(
        || dot(sub(middle(g, i), eye), dir).max(0.05),
        |h| h.0 + 0.003,
    );
    add(eye, scale(dir, distance)).map(round)
}
impl Trace {
    fn flush(&mut self) {
        if let Some(mut row) = self.previous.take() {
            if self.idle > 0.1 {
                row["wait"] = json!(round(self.idle));
            }
            writeln!(self.out, "{row}").unwrap();
        }
        self.idle = 0.;
    }
}
impl Player {
    pub(super) fn new(game: Game) -> Self {
        Self {
            game,
            trace: std::env::var_os("PC_WALK_TRACE").map(|path| Trace {
                out: File::create_new(path)
                    .expect("choose a new trace file and run one named test"),
                walk: Vec::new(),
                previous: None,
                idle: 0.,
            }),
        }
    }
    pub(super) fn recording(&self) -> bool {
        self.trace.is_some()
    }
    pub(super) fn look(&mut self, delta: [f32; 2], sensitivity: f32) {
        self.game.look(delta, sensitivity)
    }
    pub(super) fn step(&mut self, dt: f32, stick: [f32; 2]) {
        let before = self.game.feet;
        self.game.step(dt, stick);
        if let Some(trace) = &mut self.trace {
            if stick != [0.; 2] && horizontal(sub(self.game.feet, before)) > 0.0001 {
                if trace.walk.is_empty() {
                    trace.walk.push(before);
                }
                trace.walk.push(self.game.feet);
            } else if trace.walk.is_empty() {
                trace.idle += dt;
            }
        }
    }
    pub(super) fn use_at(&mut self, target: usize) {
        self.action(Button::Use, Some(target));
    }
    pub(super) fn press(&mut self, b: Button) {
        self.action(b, None)
    }
    fn action(&mut self, b: Button, sight: Option<usize>) {
        let g = &mut self.game;
        let Some(t) = &mut self.trace else {
            g.press(b);
            return;
        };
        t.flush();
        let mut row = json!({"tap":b.key()});
        if let Some(i) = sight {
            let at = g
                .flight_view(g.eye(), middle(g, i), i)
                .expect("clear view of the scene target");
            row["sight"] = json!(g.level.stage.props[i].go);
            row["aim"] = json!(at.map(round));
        } else if matches!(b, Button::Interact | Button::Use) {
            let i = g.target.expect("record the regular interaction ray");
            row["go"] = json!(g.level.stage.props[i].go);
            row["aim"] = json!(face(g, i, b == Button::Interact));
        }
        if !t.walk.is_empty() {
            t.walk.push(g.feet);
            let mut via = Vec::new();
            simplify(&t.walk, &mut via);
            row["via"] = json!(via);
            t.walk.clear();
        }
        g.press(b);
        row["grip"] = json!(g.held.map_or(0, |i| g.level.stage.props[i].go));
        row["crouch"] = json!(g.crouched);
        row["locks"] = json!(g.run.locks);
        if g.run.phase == Outcome::Escaped {
            row["exit"] = json!(true);
        }
        t.previous = Some(row);
    }
}
impl Drop for Player {
    fn drop(&mut self) {
        if let Some(t) = &mut self.trace {
            if !std::thread::panicking() {
                t.flush()
            }
        }
    }
}
