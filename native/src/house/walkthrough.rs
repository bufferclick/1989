//! This host-only driver can read the map, but can change the player, objects and
//! puzzle state only through the public look, stick and button inputs. No debug
//! door-unlock or teleport entry point is compiled into the Android game.
use super::*;
use std::{
    cmp::Reverse,
    collections::{BinaryHeap, HashMap},
};
fn aim(g: &mut Game, at: V) {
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
    g.ray(
        eye,
        scale(d, 1. / len),
        g.level.stage.player.reach,
        |t, _| t.layers & g.level.stage.player.pick_mask != 0,
    )
    .is_some_and(|v| v.1 == i)
}
const CELL: f32 = 0.68;
type Key = (i16, i16, i16);
fn key(p: V) -> Key {
    (
        (p[0] / CELL).round() as i16,
        (p[1] * 2.).round() as i16,
        (p[2] / CELL).round() as i16,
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
fn plan(g: &Game, i: usize, through_boxes: bool) -> Result<Route, String> {
    let points = samples(g, i);
    let at = points[0];
    let heuristic = |p: V| {
        let d = sub(p, at);
        horizontal(d) + 0.45 * d[1].abs()
    };
    let height = g.level.stage.player.eye;
    let start = key(g.feet);
    let mut open = BinaryHeap::from([Reverse((0u32, start))]);
    let mut known = HashMap::from([(start, (0f32, g.feet, None::<Key>))]);
    let mut visited = std::collections::HashSet::new();
    let slope = g.level.stage.player.slope_deg.to_radians().tan();
    let step = g.level.stage.player.step + g.level.stage.player.skin;
    let mut closest = (f32::INFINITY, g.feet);
    let can_open = |id: usize| {
        let p = &g.level.stage.props[id];
        p.kind == "push" && through_boxes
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
        if dd < 8. {
            for crouch in [true, false] {
                if let Some(&point) = points.iter().find(|&&point| {
                    can_hit(
                        g,
                        add(pos, [0., height * if crouch { 0.55 } else { 1. }, 0.]),
                        point,
                        i,
                    )
                }) {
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
            let q = [(k.0 + dx) as f32 * CELL, pos[1], (k.2 + dz) as f32 * CELL];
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
            if !supported {
                continue;
            }
            let mid = add(pos, scale(d, 0.5));
            let end = [q[0], y, q[2]];
            let nk = key(end);
            if visited.contains(&nk) {
                continue;
            }
            let nc = cost + h + (y - pos[1]).abs() * 0.25;
            if known.get(&nk).is_some_and(|a| a.0 <= nc) {
                continue;
            }
            let half = scale(d, 0.5);
            if !g.can_stride(pos, half, |id| !can_open(id))
                || !g.can_stride([mid[0], ym, mid[2]], half, |id| !can_open(id))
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
                g.level.stage.player.height * 0.55 - 0.18,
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
fn approach(g: &mut Game, i: usize) -> Result<(), String> {
    for cycle in 0..14 {
        if !g.crouched {
            g.press(Button::Crouch)
        }
        let route = if cycle == 0 {
            plan(g, i, true)?
        } else {
            plan(g, i, false).or_else(|_| plan(g, i, true))?
        };
        let at = route.aim;
        let mut obstructed = false;
        for next in route.steps {
            for _ in 0..42 {
                let v = sub(next, g.feet);
                if horizontal(v) < 0.027 {
                    break;
                }
                let want = v[0].atan2(v[2]);
                g.look([(want - g.yaw) / 2.5, g.pitch / 2.5], 1.);
                let from = g.feet;
                let speed = pc::gait(false, g.crouched, false).0;
                g.step(1. / 60., [0., (horizontal(v) * 60. / speed).min(1.)]);
                if horizontal(sub(from, g.feet)) < 0.0003 {
                    if g.blocking(g.feet, [want.sin() * 0.05, 0., want.cos() * 0.05], |_| true)
                        .is_some_and(|id| g.level.stage.props[id].kind == "push")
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
                    if !opened && cycle == 13 {
                        return Err(format!(
                            "stuck toward {} at {:?} -> {:?} in cycle {cycle}",
                            g.level.stage.props[i].name, g.feet, next
                        ));
                    }
                    obstructed = true;
                    break;
                }
            }
            if obstructed || horizontal(sub(next, g.feet)) > 0.15 {
                obstructed = true;
                break;
            }
        }
        if obstructed {
            continue;
        }
        if route.crouch != g.crouched {
            g.press(Button::Crouch)
        }
        aim(g, at);
        if g.target == Some(i) {
            return Ok(());
        }
        return Err(format!(
            "missed {} from {:?} wanted {at:?} actual {:?}",
            g.level.stage.props[i].name, g.feet, g.target
        ));
    }
    Err("too many door crossings".into())
}
#[test]
#[ignore = "requires the staged original PC assets"]
fn staged_walk_entire_run() {
    let path = std::path::PathBuf::from(std::env::var_os("PC_STAGE").unwrap());
    let read = |n| std::fs::read(path.join::<&str>(n)).unwrap();
    let mut g = Game::new(
        Level::load(
            &read("level.json"),
            read("vertices.bin"),
            read("indices.bin"),
            &read("collision.bin"),
        )
        .unwrap(),
    );
    g.begin(RunConfig {
        granny: false,
        difficulty: 0,
        preset: 0,
        extras: true,
        ..Default::default()
    });
    g.press(Button::Skip);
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
