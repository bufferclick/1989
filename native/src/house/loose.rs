//! Small rigid-body subset for the loose stack across the upstairs passage.
//! Never remove a solid just because the player walks into it. Move its actual
//! render/collision instance, respect walls, settle the stack, and alert Granny.
use super::*;
impl Game {
    fn bounds(&self, i: usize) -> Bounds {
        let b = self.level.physics.local_bounds[i];
        let body = self.bodies[i];
        let pivot = self.level.stage.props[i].pivot;
        if body.angle == 0. {
            return Bounds(add(b.0, body.shift), add(b.1, body.shift));
        }
        Bounds::of((0..8).map(|bits| {
            body.transform(
                std::array::from_fn(|j| if bits & (1 << j) == 0 { b.0[j] } else { b.1[j] }),
                pivot,
            )
        }))
    }
    pub(super) fn pushable(&self, i: usize) -> bool {
        let kind = self.level.stage.props[i].kind.as_str();
        kind == "push"
            || matches!(kind, "passenger_door" | "nailed_board")
                && self.run.opened[i]
                && !self.bodies[i].hidden
            || kind == "kick" && self.bodies[i].goal
    }
    pub(super) fn shove(&mut self, i: usize, dir: V) {
        let len = dot(dir, dir).sqrt();
        if len < 1e-6 {
            return;
        }
        let b = self.bounds(i);
        if !self.bodies[i].awake {
            self.hear(scale(add(b.0, b.1), 0.5))
        }
        let vel = pc::push(scale(dir, 1. / len));
        self.bodies[i].velocity[0] = vel[0];
        self.bodies[i].velocity[2] = vel[2];
        let neighbors = Bounds(sub(b.0, [0.09; 3]), add(b.1, [0.09; 3]));
        for id in 0..self.bodies.len() {
            if self.pushable(id) && self.bounds(id).overlaps(neighbors) {
                self.bodies[id].awake = true;
            }
        }
    }
    pub(super) fn tick_loose(&mut self, dt: f32) {
        if dt == 0. {
            return;
        }
        for i in 0..self.bodies.len() {
            if !self.bodies[i].awake {
                continue;
            }
            let bounds = self.bounds(i);
            let half = scale(sub(bounds.1, bounds.0), 0.5);
            let c = add(bounds.0, half);
            let mut vel = self.bodies[i].velocity;
            if let Some([limit, accel]) = self.level.stage.props[i].kick {
                // KickHatch.FixedUpdate / granny_kick_hatch_move_v1: on
                // reaching the limit apply the last force, then coast and fall.
                let b = &mut self.bodies[i];
                if b.kick_drive {
                    b.kick_drive = b.shift[0].abs() < limit;
                    vel[0] += accel * dt;
                }
            }
            let mut off = [0.; 3];
            for axis in [0, 2] {
                let d = vel[axis] * dt;
                if d.abs() < 1e-6 {
                    continue;
                }
                let mut dir = [0.; 3];
                dir[axis] = d.signum();
                let mut allowed = d.abs();
                let mut contact = None;
                for side in [-0.80, 0., 0.80] {
                    let mut o = c;
                    o[2 - axis] += side * half[2 - axis];
                    if let Some((hit, id)) =
                        self.ray(o, dir, half[axis] + allowed + 0.002, |t, id| {
                            id != i
                                && t.layers & self.level.stage.player.body_mask != 0
                                && t.normal[1].abs() < 0.6
                        })
                    {
                        let gap = (hit - half[axis] - 0.002).max(0.);
                        if gap < allowed || gap == allowed && !self.pushable(id) {
                            allowed = gap;
                            contact = Some(id);
                        }
                    }
                }
                off[axis] = allowed * d.signum();
                if let Some(j) = contact {
                    if self.pushable(i) && self.pushable(j) {
                        // These scene boxes, chair and detached door have equal
                        // Rigidbody mass. Share an approaching normal velocity;
                        // the struck body must sweep against its own obstacles.
                        // Merely waking it left two touching boxes permanently
                        // wedged even with an empty passage behind the second.
                        let other = &mut self.bodies[j];
                        if (vel[axis] - other.velocity[axis]) * d.signum() > 0. {
                            vel[axis] = (vel[axis] + other.velocity[axis]) * 0.5;
                            other.velocity[axis] = vel[axis];
                            other.awake = true;
                        }
                    } else {
                        vel[axis] = 0.;
                    }
                }
                vel[axis] *= (1. - 3.2 * dt).max(0.);
            }
            vel[1] -= 9.81 * dt;
            let dy = vel[1] * dt;
            let sign = dy.signum();
            let down = dy <= 0.;
            let origin = add(c, off);
            let mask = self.level.stage.player.body_mask;
            let support = self.ray(
                origin,
                [0., sign, 0.],
                half[1] + dy.abs() + 0.003,
                |t, id| id != i && t.layers & mask != 0 && t.normal[1].abs() > 0.5,
            );
            off[1] = if let Some((hit, _)) = support {
                vel[1] = 0.;
                (hit - half[1]).clamp(0., dy.abs()) * sign
            } else {
                dy
            };
            if support.is_some() && self.bodies[i].impact_pending {
                self.bodies[i].impact_pending = false;
                self.hear(add(c, off));
                if self.level.stage.props[i].item_id == Some(46) {
                    self.run.sound = Some("HouseVaseImpact");
                } else if self.level.stage.props[i].kind == "passenger_door" {
                    self.run.sound = Some("HouseCarImpact");
                }
            }
            let b = &mut self.bodies[i];
            b.shift = add(b.shift, off);
            b.velocity = vel;
            if dot(vel, vel) < 0.003 && down && support.is_some() && !b.kick_drive {
                b.awake = false;
                b.velocity = [0.; 3];
            }
            self.sync_collider(i);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn room() -> Game {
        let mut g = super::super::level_tests::load();
        g.begin(RunConfig {
            granny: false,
            ..Default::default()
        });
        g.press(Button::Skip);
        g
    }
    fn id(g: &Game, go: u32) -> usize {
        g.level.stage.props.iter().position(|p| p.go == go).unwrap()
    }
    #[test]
    #[ignore = "requires the staged original PC assets"]
    fn staged_box_contact_moves_the_second_body_without_passing_through_it() {
        let mut g = room();
        let a = id(&g, 1321);
        let b = id(&g, 89);
        // Isolate a contact actually observed in the upstairs passage at a
        // digitizer-quantized approach angle. No state setter in the app.
        for (i, c) in [
            (a, [-17.8544, 20.998571, -13.089689]),
            (b, [-18.016272, 20.998573, -13.782429]),
        ] {
            let box0 = g.bounds(i);
            g.bodies[i].shift = sub(c, scale(add(box0.0, box0.1), 0.5));
            g.sync_collider(i);
        }
        let before = [g.bodies[a].shift[2], g.bodies[b].shift[2]];
        for _ in 0..20 {
            g.shove(a, [0., 0., -1.]);
            g.tick_loose(1. / 60.);
            assert!(g.bounds(a).0[2] + 0.006 >= g.bounds(b).1[2]);
        }
        assert!(g.bodies[a].shift[2] < before[0] - 0.08 && g.bodies[b].shift[2] < before[1] - 0.08);
    }
    #[test]
    #[ignore = "requires the staged original PC assets"]
    fn staged_contact_releases_hatch_to_force_and_gravity() {
        let mut g = room();
        let i = id(&g, 1120);
        let at = g.level.stage.props[i].pivot;
        let [limit, _] = g.level.stage.props[i].kick.unwrap();
        g.tick_loose(1. / 60.);
        assert_eq!(g.bodies[i].shift, [0.; 3]);
        g.feet = add(at, [-0.22, -1.04, 0.]);
        g.find_zone();
        assert!(g.bodies[i].goal && g.bodies[i].awake && g.bodies[i].kick_drive);
        for _ in 0..3 {
            g.tick_loose(1. / 60.);
        }
        assert!(
            g.bodies[i].shift[0] > 0. && g.bodies[i].shift[0] < 0.1 && g.bodies[i].shift[1] < 0.
        );
        for _ in 0..180 {
            g.tick_loose(1. / 60.);
        }
        let b = g.bodies[i];
        assert!(
            b.shift[0] >= limit && b.shift[1] < -0.5 && !b.kick_drive && !b.hidden,
            "{:?}",
            b.shift
        );
    }
}
