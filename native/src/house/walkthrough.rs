//! This host-only driver can read the map, but can change the player, objects and
//! puzzle state only through the public look, stick and button inputs. No debug
//! door-unlock or teleport entry point is compiled into the Android game.
#[cfg(not(target_os = "android"))]
mod handset;
mod record;
use super::*;
use record::Player;
use std::{
    cmp::Reverse,
    collections::{BinaryHeap, HashMap, HashSet},
};
fn aim(g: &mut Player, at: V) {
    let [x, y, z] = sub(at, g.eye());
    g.look(
        [
            (x.atan2(z) - g.yaw) / 2.5,
            (g.pitch - y.atan2(x.hypot(z))) / 2.5,
        ],
        1.,
    );
}
fn middle(g: &Game, i: usize) -> V {
    let mut lo = [1e20f32; 3];
    let mut hi = [-1e20f32; 3];
    for v in g.level.physics.dynamic[i].iter().flat_map(|t| t.v) {
        for j in 0..3 {
            lo[j] = lo[j].min(v[j]);
            hi[j] = hi[j].max(v[j]);
        }
    }
    g.bodies[i].transform(scale(add(lo, hi), 0.5), g.level.stage.props[i].pivot)
}
fn can_hit(g: &Game, eye: V, at: V, i: usize) -> bool {
    let d = sub(at, eye);
    let len = dot(d, d).sqrt();
    if len > g.level.stage.player.reach + 0.5 || len < 0.01 {
        return false;
    }
    g.pick(eye, scale(d, 1. / len), g.level.stage.player.reach - 0.08) == Some(i)
}

type Key = (i16, i16, i16);
fn key(p: V, cell: f32) -> Key {
    (
        (p[0] / cell).round() as i16,
        (p[1] * 2.).round() as i16,
        (p[2] / cell).round() as i16,
    )
}
fn horizontal(d: V) -> f32 {
    d[0].hypot(d[2])
}
struct Route {
    steps: Vec<V>,
    crouch: bool,
    aim: V,
}
fn samples(g: &Game, i: usize) -> Vec<V> {
    let mut pts = vec![middle(g, i)];
    let ts = &g.level.physics.dynamic[i];
    for t in ts.iter().step_by((ts.len() / 24).max(1)) {
        pts.push(g.bodies[i].transform(
            scale(t.v.into_iter().fold([0.; 3], add), 1. / 3.),
            g.level.stage.props[i].pivot,
        ));
    }
    pts
}
#[derive(Clone, Copy, PartialEq)]
enum Action {
    Touch,
    FromWindow,
}
fn plan(
    action: Action,
    g: &Player,
    i: usize,
    through_boxes: bool,
    max_fall: f32,
    cell: f32,
    excluded: &HashSet<(Key, Key)>,
    missed: &HashSet<(Key, bool)>,
) -> Result<Route, String> {
    let points = samples(g, i);
    let at = points[0];
    let heuristic = |p: V| {
        let d = sub(p, at);
        horizontal(d) + 0.45 * d[1].abs()
    };
    let height = g.level.stage.player.eye;
    let start = key(g.feet, cell);
    let mut open = BinaryHeap::from([Reverse((0u32, start))]);
    let mut known = HashMap::from([(start, (0f32, g.feet, None::<Key>))]);
    let mut visited = std::collections::HashSet::new();
    let mut margins = HashMap::new();
    let step = g.level.stage.player.step + g.level.stage.player.skin;
    let mut closest = (f32::INFINITY, g.feet);
    let can_open = |id: usize| {
        let p = &g.level.stage.props[id];
        (g.pushable(id) || p.kind == "kick") && through_boxes
            || p.kind == "door"
                && !g.bodies[id].goal
                && (p.needs == 0
                    || g.held
                        .is_some_and(|k| g.level.stage.props[k].item_id == Some(p.needs))
                    || g.run.opened[id])
    };
    while let Some(Reverse((_, k))) = open.pop() {
        if !visited.insert(k) {
            continue;
        }
        let (cost, pos, _) = known[&k];
        let dd = heuristic(pos);
        if dd < closest.0 {
            closest = (dd, pos)
        }
        if dd < if action == Action::Touch { 8. } else { 21. } {
            for crouch in [true, false] {
                if missed.contains(&(k, crouch)) || !crouch && !g.can_stand_at(pos) {
                    continue;
                }
                let eye = add(
                    pos,
                    [
                        0.,
                        if crouch {
                            g.level.stage.player.crouch_eye
                        } else {
                            height
                        },
                        0.,
                    ],
                );
                let view = match action {
                    Action::Touch => points.iter().copied().find(|&p| can_hit(g, eye, p, i)),
                    Action::FromWindow => g.flight_view(eye, at, i),
                };
                if let Some(point) = view {
                    let mut steps = Vec::new();
                    let mut rev = k;
                    while let Some(prev) = known[&rev].2 {
                        steps.push(known[&rev].1);
                        rev = prev
                    }
                    steps.reverse();
                    return Ok(Route {
                        steps,
                        crouch,
                        aim: point,
                    });
                }
            }
        }
        if visited.len() > 45000 {
            break;
        }
        for (dx, dz) in [
            (-1, -1),
            (-1, 0),
            (-1, 1),
            (0, -1),
            (0, 1),
            (1, -1),
            (1, 0),
            (1, 1),
        ] {
            let q = [(k.0 + dx) as f32 * cell, pos[1], (k.2 + dz) as f32 * cell];
            if q[0].abs() > 48. || q[2].abs() > 58. {
                continue;
            }
            let d = sub(q, pos);
            let h = horizontal(d);
            let mut y = pos[1];
            let mut ym = y;
            let splits = (h / 0.095).ceil() as u32;
            let mut supported = true;
            for n in 1..=splits {
                let t = n as f32 / splits as f32;
                let x = add(pos, scale(d, t));
                if let Some(f) = g.floor([x[0], y, x[2]], step, 0.21) {
                    y = f;
                    if n <= splits / 2 {
                        ym = y
                    }
                } else {
                    supported = false;
                    break;
                }
            }
            if !supported && max_fall == 0. {
                continue;
            }
            if !supported {
                // Ledges are traversable by falling, not by stepping directly to a
                // floor several metres lower. Replay the same 60 Hz horizontal and
                // vertical sweeps as the driver, then settle at the far edge.
                let mut cur = pos;
                let mut ok = true;
                let ticks = (h / (2.8 / 60.)).ceil() as u32;
                let fall = g.level.stage.player.fall_speed / 60.;
                for _ in 0..ticks {
                    let rem = [q[0] - cur[0], 0., q[2] - cur[2]];
                    let len = horizontal(rem);
                    if len < 1e-6 {
                        break;
                    }
                    let inc = scale(rem, (2.8 / 60. / len).min(1.));
                    if !g.can_stride(cur, inc, |id| !can_open(id)) {
                        ok = false;
                        break;
                    }
                    cur = add(cur, inc);
                    cur[1] = g.floor(cur, step, fall + 0.02).unwrap_or(cur[1] - fall);
                }
                if !ok {
                    continue;
                }
                let Some(landing) = g.floor(cur, step, 6.) else {
                    continue;
                };
                if pos[1] - landing > max_fall {
                    continue;
                }
                y = landing;
                ym = (y + pos[1]) * 0.5;
            }
            let mid = add(pos, scale(d, 0.5));
            let end = [q[0], y, q[2]];
            let nk = key(end, cell);
            if visited.contains(&nk) || excluded.contains(&(k, nk)) {
                continue;
            }
            // A fingertip cannot hold a line a fraction of a millimetre from
            // a wall. Prefer the centre of a passage for the device fixture.
            let margin = if g.recording() {
                *margins.entry(nk).or_insert_with(|| {
                    let eye = add(end, [0., 0.9, 0.]);
                    if [[-1., 0., 0.], [1., 0., 0.], [0., 0., -1.], [0., 0., 1.]]
                        .into_iter()
                        .any(|d| {
                            g.ray(eye, d, 0.52, |t, id| {
                                t.layers & g.level.stage.player.body_mask != 0
                                    && t.normal[1].abs() < 0.6
                                    && !can_open(id)
                            })
                            .is_some()
                        })
                    {
                        1.8
                    } else {
                        0.
                    }
                })
            } else {
                0.
            };
            let nc = cost + h + margin + (y - pos[1]).abs() * 0.25;
            if known.get(&nk).is_some_and(|a| a.0 <= nc) {
                continue;
            }
            let half = scale(d, 0.5);
            if supported
                && (!g.can_stride(pos, half, |id| !can_open(id))
                    || !g.can_stride([mid[0], ym, mid[2]], half, |id| !can_open(id)))
            {
                let mut p = pos;
                let n = (h / 0.046).ceil() as usize;
                let increment = scale(d, 1. / n as f32);
                let mut ok = true;
                for _ in 0..n {
                    if !g.can_stride(p, increment, |id| !can_open(id)) {
                        ok = false;
                        break;
                    }
                    p = add(p, increment);
                    if let Some(y) = g.floor(p, step, 0.21) {
                        p[1] = y
                    } else {
                        ok = false;
                        break;
                    }
                }
                if !ok {
                    continue;
                }
            }
            if g.ray(
                add(end, [0., 0.18, 0.]),
                [0., 1., 0.],
                g.level.stage.player.crouch_height - 0.18,
                |t, id| t.layers & g.level.stage.player.body_mask != 0 && !can_open(id),
            )
            .is_some()
            {
                continue;
            }
            known.insert(nk, (nc, end, Some(k)));
            open.push(Reverse(((nc + 1.4 * heuristic(end)).to_bits(), nk)))
        }
    }
    Err(format!(
        "no walking path to {} at {at:?} from {:?} after {} cells, nearest {:?}",
        g.level.stage.props[i].name,
        g.feet,
        visited.len(),
        closest
    ))
}
fn approach(g: &mut Player, i: usize) -> Result<(), String> {
    approach_for(g, i, Action::Touch)
}
fn approach_for(g: &mut Player, i: usize, action: Action) -> Result<(), String> {
    let mut excluded = HashSet::new();
    let mut missed = HashSet::new();
    let mut cell = 0.68;
    for cycle in 0..36 {
        if g.bodies[i].hidden {
            return Err(format!("{} is still hidden", g.level.stage.props[i].name));
        }
        if !g.crouched {
            g.press(Button::Crouch);
            for _ in 0..16 {
                g.step(1. / 60., [0.; 2])
            }
        }
        let routes = |can_push| {
            let search = |drop| plan(action, g, i, can_push, drop, cell, &excluded, &missed);
            search(0.)
                .or_else(|err| {
                    if g.recording() {
                        search(1.25)
                    } else {
                        Err(err)
                    }
                })
                .or_else(|_| search(7.5))
        };
        // A phone replay should favor clear passages over squeezing a loose stack
        // into one exact arrangement on a reference 60 Hz time step.
        let result = if cycle == 0 && !g.recording() {
            routes(true)
        } else {
            routes(false).or_else(|_| routes(true))
        };
        let route = match result {
            Ok(r) => r,
            Err(_) if cell > 0.4 => {
                cell = 0.34;
                excluded.clear();
                missed.clear();
                continue;
            }
            Err(e) => return Err(e),
        };
        let at = route.aim;
        let candidate = key(route.steps.last().copied().unwrap_or(g.feet), cell);
        let mut obstructed = false;
        for next in route.steps {
            let start_cell = key(g.feet, cell);
            for _ in 0..42 {
                let v = sub(next, g.feet);
                if horizontal(v) < 0.027 {
                    break;
                }
                let want = v[0].atan2(v[2]);
                g.look([(want - g.yaw) / 2.5, g.pitch / 2.5], 1.);
                let from = g.feet;
                let speed = pc::gait(false, g.crouched, false).0;
                // Sliding diagonally along a closed leaf can make progress on one
                // axis forever without crossing it. Aim the actual pick ray at the
                // obstructing door before trying to walk through its planned opening.
                if let Some(door) = g
                    .blocking(from, scale([want.sin(), 0., want.cos()], 2.6), |_| true)
                    .filter(|&j| g.level.stage.props[j].kind == "door" && !g.bodies[j].goal)
                {
                    if let Some(point) = samples(g, door)
                        .into_iter()
                        .find(|&at| can_hit(g, g.eye(), at, door))
                    {
                        aim(g, point);
                        g.press(Button::Interact);
                        if g.bodies[door].goal {
                            for _ in 0..80 {
                                g.step(1. / 60., [0.; 2])
                            }
                            obstructed = true;
                            break;
                        }
                        g.look([(want - g.yaw) / 2.5, g.pitch / 2.5], 1.);
                    }
                }
                g.step(1. / 60., [0., (horizontal(v) * 60. / speed).min(1.)]);
                if horizontal(sub(from, g.feet)) < 0.0003 {
                    if g.blocking(g.feet, [want.sin() * 0.05, 0., want.cos() * 0.05], |_| true)
                        .is_some_and(|id| g.pushable(id))
                    {
                        continue;
                    }
                    let mut opened = false;
                    for y in [1.4, 0.5, 2.4] {
                        let eye = g.eye();
                        let to = add(
                            [eye[0], g.feet[1] + y, eye[2]],
                            [want.sin() * 1.6, 0., want.cos() * 1.6],
                        );
                        aim(g, to);
                        if let Some(d) = g.target.filter(|&id| {
                            g.level.stage.props[id].kind == "door" && !g.bodies[id].goal
                        }) {
                            g.press(Button::Interact);
                            if g.bodies[d].goal {
                                opened = true;
                                for _ in 0..80 {
                                    g.step(1. / 60., [0.; 2])
                                }
                                break;
                            }
                        }
                    }
                    if !opened && cycle == 35 {
                        return Err(format!(
                            "stuck toward {} at {:?} -> {:?} in cycle {cycle}; blocking {:?}",
                            g.level.stage.props[i].name,
                            g.feet,
                            next,
                            g.blocking(g.feet, scale([want.sin(), 0., want.cos()], 0.047), |_| {
                                true
                            })
                            .map(|i| (g.level.stage.props[i].go, g.bodies[i].goal))
                        ));
                    }
                    if !opened {
                        excluded.insert((key(g.feet, cell), key(next, cell)));
                        excluded.insert((start_cell, key(next, cell)));
                    }
                    if cycle > 0 {
                        eprintln!(
                            "cycle {cycle}: at {:?} to {:?}: blocking {:?} opened {}",
                            g.feet,
                            next,
                            g.blocking(g.feet, scale([want.sin(), 0., want.cos()], 0.047), |_| {
                                true
                            })
                            .map(|j| g.level.stage.props[j].go),
                            opened
                        )
                    }
                    obstructed = true;
                    break;
                }
            }
            if !obstructed && g.feet[1] > next[1] + 0.25 {
                for _ in 0..65 {
                    let was = g.feet[1];
                    g.step(1. / 60., [0.; 2]);
                    if (was - g.feet[1]).abs() < 1e-4 || g.feet[1] <= next[1] + 0.03 {
                        break;
                    }
                }
            }
            if obstructed
                || horizontal(sub(next, g.feet)) > 0.15
                || (g.feet[1] - next[1]).abs() > 0.28
            {
                if !obstructed {
                    excluded.insert((key(g.feet, cell), key(next, cell)));
                    excluded.insert((start_cell, key(next, cell)));
                }
                if cycle > 0 && !obstructed {
                    eprintln!("cycle {cycle}: diverged at {:?} to {:?}", g.feet, next);
                }
                obstructed = true;
                break;
            }
        }
        if obstructed {
            continue;
        }
        if route.crouch != g.crouched {
            g.press(Button::Crouch);
            for _ in 0..16 {
                g.step(1. / 60., [0.; 2])
            }
        }
        if action == Action::FromWindow {
            if let Some(p) = g.flight_view(g.eye(), middle(g, i), i) {
                aim(g, p);
                return Ok(());
            }
        } else {
            aim(g, at);
            if g.target == Some(i) {
                return Ok(());
            }
            if let Some(p) = samples(g, i)
                .into_iter()
                .find(|&p| can_hit(g, g.eye(), p, i))
            {
                aim(g, p);
                if g.target == Some(i) {
                    return Ok(());
                }
            }
        }
        // A stair lip can settle to the next tread while the camera stands up.
        // Keep the real hit test authoritative. Try another visible viewpoint.
        missed.insert((candidate, route.crouch));
        missed.insert((key(g.feet, cell), route.crouch));
    }
    Err(format!(
        "could not reach {} after replanning",
        g.level.stage.props[i].name
    ))
}
#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_walk_entire_run() {
    let mut g = game(1, true);
    let inputs: &[(i32, &str, u32)] = &[
        (0, "drawer", 551),
        (2, "item", 0),
        (0, "lock", 507),
        (0, "cover", 940),
        (0, "lock", 942),
        (7, "item", 0),
        (0, "window", 150),
        (0, "winch", 1116),
        (0, "crank", 1286),
        (14, "item", 0),
        (0, "window", 150),
        (0, "plank", 394),
        (0, "plank", 394),
        (0, "window", 150),
        (15, "item", 0),
        (0, "window", 150),
        (0, "lock", 971),
        (24, "item", 0),
        (0, "door", 614),
        (16, "item", 0),
        (0, "exit", 4062),
    ];
    for &(item, kind, go) in inputs {
        let i = g
            .level
            .stage
            .props
            .iter()
            .position(|p| {
                if item > 0 {
                    p.item_id == Some(item)
                } else {
                    p.go == go && p.kind == kind
                }
            })
            .unwrap();
        eprintln!(
            "Walking to {} ({})…",
            g.level.stage.props[i].name, g.level.stage.props[i].go
        );
        approach(&mut g, i).unwrap();
        g.press(Button::Interact);
        if item > 0 {
            assert_eq!(g.held, Some(i))
        }
        for _ in 0..if go == 1286 {
            600
        } else if go == 150 {
            150
        } else {
            80
        } {
            g.step(1. / 60., [0.; 2])
        }
    }
    assert_eq!(g.run.phase, Outcome::Escaped);
}
// One tick here represents the same 60 Hz gameplay input loop as the handset.
fn advance(g: &mut Player, ticks: usize) {
    for _ in 0..ticks {
        g.step(1. / 60., [0.; 2]);
    }
}
fn object(g: &Game, go: u32) -> usize {
    g.level.stage.props.iter().position(|p| p.go == go).unwrap()
}
fn visit(g: &mut Player, go: u32) -> usize {
    let i = object(g, go);
    approach(g, i).unwrap_or_else(|why| panic!("{} ({go}): {why}", g.level.stage.props[i].name));
    g.press(Button::Interact);
    if g.level.stage.props[i].kind == "item" {
        assert_eq!(g.held, Some(i));
    }
    i
}
fn use_object(g: &mut Player, go: u32) {
    visit(g, go);
    advance(
        g,
        match go {
            114 => 1,
            1286 => 600,
            _ => 150,
        },
    );
}
fn game(preset: usize, extras: bool) -> Player {
    play(preset, extras, 0, false)
}
fn play(preset: usize, extras: bool, difficulty: usize, extra_locks: bool) -> Player {
    let mut game = super::level_tests::load();
    game.begin(RunConfig {
        preset: preset - 1,
        extras,
        extra_locks,
        difficulty,
        granny: false,
        ..Default::default()
    });
    let mut g = Player::new(game);
    g.press(Button::Skip);
    g
}
#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_base_feeder_and_trunk() {
    let mut g = game(3, false);
    let nest = object(&g, 182);
    let food = object(&g, 113);
    let out = object(&g, 756);
    let eating = object(&g, 25);
    let back = object(&g, 393);
    assert!(!g.bodies[nest].hidden && g.bodies[food].hidden);
    visit(&mut g, 7151);
    visit(&mut g, 114);
    assert!(g.held.is_none() && g.bodies[nest].hidden && !g.bodies[out].hidden);
    advance(&mut g, 71);
    assert!(g.bodies[out].hidden && !g.bodies[eating].hidden && !g.bodies[food].hidden);
    visit(&mut g, 4420);
    assert!(g.bodies[nest].hidden);
    advance(&mut g, 650);
    assert!(!g.bodies[nest].hidden && g.bodies[back].hidden && g.bodies[food].hidden);
    for go in [507, 940, 942, 499, 5828, 994, 2070, 394, 394] {
        visit(&mut g, go);
        advance(&mut g, 150);
    }
    assert_eq!(g.run.locks & 6, 6);
    assert_eq!(g.run.plank, 2);
}
#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_base_melon_release() {
    let mut g = game(2, false);
    let key = object(&g, 4311);
    assert!(g.bodies[key].hidden);
    visit(&mut g, 4583);
    visit(&mut g, 150);
    advance(&mut g, 150);
    visit(&mut g, 4);
    assert!(g.held.is_none());
    visit(&mut g, 582);
    advance(&mut g, 49);
    assert!(g.bodies[key].hidden);
    advance(&mut g, 2);
    assert!(!g.bodies[key].hidden);
    advance(&mut g, 120);
    visit(&mut g, 4311);
    visit(&mut g, 582);
    advance(&mut g, 180);
    assert_eq!(g.held, Some(key));
    assert!(g.bodies[key].hidden);
}
#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_base_front_door_escape() {
    walk_preset_three(false);
}
#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_base_front_door_with_extra_locks() {
    walk_preset_three(true);
}
fn walk_preset_three(extra_locks: bool) {
    let mut g = play(3, false, usize::from(extra_locks), extra_locks);
    assert_eq!(g.run.required, if extra_locks { 63 } else { 7 });
    // Only the planner reads scene state. Equipment, gates, player travel and
    // the ending are all driven by the same controls as the touch HUD.

    for go in [
        7151, 114, 4420, 507, 940, 942, 499, 5828, 994, 2070, 394, 394,
    ] {
        use_object(&mut g, go)
    }
    assert_eq!((g.run.locks, g.run.plank), (6, 2));
    let key = object(&g, 516);
    assert!(g.bodies[key].hidden);
    for go in [5744, 175, 659, 4062] {
        use_object(&mut g, go)
    }
    assert!(g.held.is_none() && g.bodies[key].hidden);
    advance(&mut g, 4200);
    assert!(!g.bodies[key].hidden);
    for go in [516, 1588, 8172, 1226] {
        use_object(&mut g, go)
    }
    assert!(g.bodies[object(&g, 1518)].shift[1] > 4. && g.held.is_none());
    use_object(&mut g, 5004);
    assert!(g.feet[1] < 4. && g.feet[2] < -33.);
    for go in [4062, 150, 1116, 1286, 4583, 4, 582, 4374, 150, 971] {
        use_object(&mut g, go)
    }
    assert_eq!(g.run.locks, 7);
    assert_eq!(g.run.phase, Outcome::Playing);
    // The optional code is underneath the stairs, *behind* the remote door.
    if extra_locks {
        for go in [3569, 614, 3099, 1214] {
            use_object(&mut g, go)
        }
        assert_eq!(g.run.locks, 15);
        for go in [4969, 796] {
            use_object(&mut g, go)
        }
        assert_eq!(g.run.locks, 31);
        assert!(g.held.is_none());
    }
    for go in [3907, 91, 1112, 174] {
        use_object(&mut g, go)
    }
    let (tin, driver) = (g.level.stage.cabinet.tin, g.level.stage.cabinet.driver);
    assert_eq!(g.held, Some(g.level.stage.cabinet.bow));
    assert!(g.charged() && g.bodies[driver].root_layer == 0);
    approach(&mut g, tin).unwrap();
    g.press(Button::Use);
    assert!(!g.charged() && !g.run.opened[tin]);
    advance(&mut g, 150);
    assert!(g.run.opened[tin]);
    use_object(&mut g, 1380);
    if extra_locks {
        for go in [259, 576, 872, 1163, 317] {
            use_object(&mut g, go)
        }
        assert!(g.bodies[object(&g, 317)].hidden);
        assert_eq!(g.run.locks, 31);
        use_object(&mut g, 316);
        assert_eq!(g.run.locks, 63);
    }
    for go in [236, 348, 5345, 533, 4992, 813, 1101, 8144] {
        use_object(&mut g, go)
    }
    let master = object(&g, 4311);
    assert!(g.bodies[master].hidden);
    for go in [813, 4311, 150, 4062] {
        use_object(&mut g, go)
    }
    assert_eq!(g.held, Some(master));
    assert_eq!(g.run.phase, Outcome::Escaped);
}

#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_base_steel_latch() {
    let mut g = game(5, false);
    for go in [3907, 91, 1112, 174] {
        visit(&mut g, go);
        advance(&mut g, 100)
    }
    let tin = object(&g, 1191);
    let steel = object(&g, 624);
    let target = object(&g, 1211);
    let dart = object(&g, 174);
    assert!(g.charged() && g.bodies[dart].hidden);
    let floor = add(g.eye(), [0., -2., 0.]);
    aim(&mut g, floor);
    g.press(Button::Use);
    assert!(!g.charged() && !g.bodies[dart].hidden);
    let first = g.bodies[dart].shift;
    advance(&mut g, 100);
    let stuck = g.bodies[dart].shift;
    assert_ne!(first, stuck);
    g.press(Button::Use);
    advance(&mut g, 40);
    assert_eq!(g.bodies[dart].shift, stuck);
    assert!(!g.run.opened[tin] && !g.run.opened[steel]);
    visit(&mut g, 416);
    advance(&mut g, 80);
    assert!(g.charged());
    // This plate is on the other side of the door. Interact at the crosshair
    // is not a substitute for using the loaded scene prop from a clear view.
    approach_for(&mut g, target, Action::FromWindow).unwrap();
    assert!(horizontal(sub(g.eye(), middle(&g, target))) > g.level.stage.player.reach);
    g.press(Button::Use);
    assert!(!g.run.opened[steel] && !g.charged());
    advance(&mut g, 100);
    assert!(g.run.opened[steel] && g.bodies[target].goal);
    assert!(!g.bodies[steel].goal);
    visit(&mut g, 624);
    advance(&mut g, 120);
    assert!(g.bodies[steel].open > 0.99);
}

fn glove_key(g: &mut Player) {
    let door = object(g, 640);
    let glove = object(g, 1132);
    let key = object(g, 3907);
    approach(g, door).unwrap();
    assert_eq!(g.target, Some(door));
    assert!(!g.pushable(door));
    assert!(!can_hit(g, g.eye(), middle(g, key), key));
    let start = g.bodies[door].shift;
    g.press(Button::Interact);
    assert!(g.pushable(door) && g.bodies[door].awake);
    assert_ne!(g.target, Some(door));
    advance(g, 150);
    assert_ne!(g.bodies[door].shift, start);
    assert!(!g.bodies[door].hidden);
    use_object(g, 1132);
    assert!(g.bodies[glove].open > 0.99 && g.bodies[glove].angle.abs() > 1.);
    use_object(g, 3907);
    assert_eq!(g.held, Some(key));
}
#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_garage_key_from_bedroom() {
    glove_key(&mut play(4, false, 1, false));
}
#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_hide_in_car_with_glovebox_key() {
    let mut g = play(4, false, 1, false);
    glove_key(&mut g);
    let key = g.held;
    // The seat trigger is on the OTHER side of the car. Being able to
    // interact with the glove compartment must not put the player in it.
    assert_ne!(g.context_name(), "Hide in car");
    for (x, z) in [(-2.8, -3.), (-2.8, 2.85), (3.34, 2.78)] {
        for _ in 0..360 {
            let delta = [x - g.feet[0], 0., z - g.feet[2]];
            let dist = horizontal(delta);
            if dist < 0.025 {
                break;
            }
            g.look(
                [(delta[0].atan2(delta[2]) - g.yaw) / 2.5, g.pitch / 2.5],
                1.,
            );
            let speed = pc::gait(false, g.crouched, false).0;
            g.step(1. / 60., [0., (dist * 60. / speed).min(1.)]);
        }
        assert!((x - g.feet[0]).hypot(z - g.feet[2]) < 0.03);
    }
    assert_eq!(g.context_name(), "Hide in car");
    g.press(Button::Secondary);
    let cam = g.eye();
    let at = g.feet;
    let camera_error = sub(cam, [3.01196, 4.935026, 0.582207]);
    assert!(dot(camera_error, camera_error) < 1e-6);
    assert_eq!(g.context_name(), "Leave hiding place");
    assert!(g.target.is_none() && !g.shows(Button::Drop) && !g.shows(Button::Interact));
    g.press(Button::Secondary); // too soon to get back out
    for _ in 0..70 {
        g.step(1. / 60., [1., 1.]);
    }
    assert_eq!((g.feet, g.eye(), g.held), (at, cam, key));
    g.press(Button::Secondary);
    assert!(g.run.hiding.is_none() && g.shows(Button::Drop));
    assert!(horizontal(sub(g.feet, [3.339504, 0., 2.682247])) < 0.002);
    assert!((g.yaw - std::f32::consts::FRAC_PI_2).abs() < 0.001);
    assert_eq!(g.held, key);
}
#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_base_garage_and_cellar_escape() {
    let mut g = play(4, false, 1, false);
    assert_eq!(g.run.required, 15);
    for go in [4420, 507, 940, 942] {
        use_object(&mut g, go);
    }
    glove_key(&mut g);
    for go in [91, 1112, 416] {
        use_object(&mut g, go);
    }
    use_loaded_item(&mut g, 1211);
    for go in [624, 2070, 394, 394, 1112, 174] {
        use_object(&mut g, go);
    }
    assert_eq!((g.run.plank, g.run.locks), (2, 6));
    use_loaded_item(&mut g, 1191);
    for go in [1380, 236, 348, 4374, 971, 3099, 1214] {
        use_object(&mut g, go);
    }
    assert_eq!(g.run.locks, 15);
    // Preset four's book is behind the old cellar's secret panel, not in the bedroom.
    for go in [1100, 5744, 175, 659, 4062] {
        use_object(&mut g, go);
    }
    assert_eq!(g.run.phase, Outcome::Playing);
    advance(&mut g, 4200);
    let cover = object(&g, 1587);
    for go in [516, 1588] {
        use_object(&mut g, go);
    }
    // Open the appliance before reaching for the crank, rather than trying
    // to pick it through a sliver between door and cabinet from the side.
    let micro = object(&g, 1331);
    assert!(!g.run.opened[micro] && g.bodies[micro].angle == 0.);
    use_object(&mut g, 1331);
    assert!(g.bodies[micro].open == 1. && g.bodies[micro].angle.abs() > 1.8);
    for go in [8172, 1226, 1380, 106, 706, 790] {
        use_object(&mut g, go);
    }
    assert!(!g.bodies[cover].hidden);
    use_object(&mut g, 799);
    assert!(g.bodies[cover].hidden);
    for go in [4311, 4062] {
        use_object(&mut g, go);
    }
    assert_eq!(g.held, Some(object(&g, 4311)));
    assert_eq!(g.run.phase, Outcome::Escaped);
}

fn use_loaded_item(g: &mut Player, go: u32) {
    let target = object(g, go);
    assert!(g.charged());
    approach_for(g, target, Action::FromWindow).unwrap();
    g.use_at(target);
    advance(g, 150);
    assert!(!g.charged());
}

#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_base_fifth_preset_master_key_is_not_enough() {
    let mut g = play(5, false, 1, false);
    assert_eq!(g.run.required, 15);
    // The hammer is in the well, not on the nearby spider-cellar floor.
    let bucket = object(&g, 426);
    let hammer = object(&g, 2070);
    assert_eq!(g.run.drawer_items[hammer], Some(bucket));
    for go in [1252, 5004, 150, 1116, 1286] {
        use_object(&mut g, go)
    }
    assert!(g.bodies[bucket].shift[1] > 7.4);
    for go in [
        2070, 150, 394, 394, 144, 1328, 1287, 811, 4420, 507, 940, 942,
    ] {
        use_object(&mut g, go)
    }
    assert_eq!((g.run.locks, g.run.plank), (6, 2));
    for go in [326, 3099, 1214] {
        use_object(&mut g, go)
    }
    assert_eq!((g.run.locks, g.run.plank), (14, 2));
    // The car key is behind the screwed cover this time. The seed for the
    // crow is in the locked trunk; it is not supplied at the feeding plate.
    for go in [407, 3907, 91, 1112, 416] {
        use_object(&mut g, go)
    }
    use_loaded_item(&mut g, 1191);
    for go in [1380, 236, 348, 5828, 994, 7151, 150, 114, 4311] {
        use_object(&mut g, go)
    }
    assert_eq!(g.held, Some(object(&g, 4311)));
    for go in [150, 4062] {
        use_object(&mut g, go)
    }
    // Even after both wires, code, nails and the real master key, the
    // uncut melon in the cellar coffin still contains the padlock key.
    assert_eq!(g.run.required & !g.run.locks, 1);
    assert_eq!((g.run.phase, g.run.day), (Outcome::Playing, 1));
    assert_eq!(g.held, Some(object(&g, 4311)));
}

#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_attic_boards_to_fifth_preset_pliers() {
    let mut g = play(5, false, 1, false);
    let boards = [144, 1328, 1287].map(|id| object(&g, id));
    let pliers = object(&g, 4420);
    let drawer = object(&g, 811);
    assert_eq!(g.run.drawer_items[pliers], Some(drawer));
    use_object(&mut g, 144);
    assert!(!g.run.opened[boards[0]] && g.held.is_none());
    for go in [1252, 5004, 150, 1116, 1286, 2070, 150] {
        use_object(&mut g, go);
    }
    let hammer = object(&g, 2070);
    for i in boards {
        assert!(!g.pushable(i));
        approach(&mut g, i).unwrap();
        g.press(Button::Interact);
        assert!(g.pushable(i) && g.bodies[i].awake && !g.bodies[i].hidden);
        assert_eq!(g.run.sound, Some("HousePlank"));
        assert_eq!(g.held, Some(hammer));
        advance(&mut g, 80);
    }
    let plank = boards[1];
    approach(&mut g, plank).unwrap();
    g.press(Button::Interact);
    assert_eq!(g.held, Some(plank));
    assert!(g.bodies[plank].hidden && !g.pushable(plank));
    let cam = g.camera(16. / 9., 65.);
    assert!(g
        .level
        .stage
        .batches
        .iter()
        .any(|b| b.9 == -2 && g.visible(b, &cam)));
    use_object(&mut g, 811);
    // Taking the pliers drops the actual held board, not a duplicate at
    // its old nailed position. Its long axis follows the camera's drop pose.
    approach(&mut g, pliers).unwrap();
    let drop_up = cross(g.forward(), [g.yaw.cos(), 0., -g.yaw.sin()]);
    g.press(Button::Interact);
    let board_up = g.bodies[plank].rotate([0.01308883, 0.99991434, 0.], false);
    assert!(dot(drop_up, board_up) > 0.999 && g.bodies[plank].awake);
    assert!(!g.bodies[plank].hidden && g.held == Some(pliers));
    for go in [507, 940, 942] {
        use_object(&mut g, go);
    }
    assert!(g.bodies[drawer].open > 0.99);
    assert_eq!((g.run.locks, g.held), (6, Some(pliers)));
}
