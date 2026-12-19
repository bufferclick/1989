//! Small rigid-body subset for the loose stack across the upstairs passage.
//! Never remove a solid just because the player walks into it. Move its actual
//! render/collision instance, respect walls, settle the stack, and alert Granny.
use super::*;
impl Game {
    fn bounds(&self, i: usize) -> Bounds {
        let b = self.level.physics.local_bounds[i];
        let off = self.bodies[i].shift;
        Bounds(add(b.0, off), add(b.1, off))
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
        for (id, p) in self.level.stage.props.iter().enumerate() {
            if p.kind == "push" && self.bounds(id).overlaps(neighbors) {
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
            let mut off = [0.; 3];
            for axis in [0, 2] {
                let d = vel[axis] * dt;
                if d.abs() < 1e-6 {
                    continue;
                }
                let mut dir = [0.; 3];
                dir[axis] = d.signum();
                let mut allowed = d.abs();
                for side in [-0.80, 0., 0.80] {
                    let mut o = c;
                    o[2 - axis] += side * half[2 - axis];
                    if let Some((hit, _)) = self.ray(o, dir, half[axis] + allowed, |t, id| {
                        id != i
                            && t.layers & self.level.stage.player.body_mask != 0
                            && t.normal[1].abs() < 0.6
                    }) {
                        allowed = allowed.min((hit - half[axis] - 0.002).max(0.))
                    }
                }
                off[axis] = allowed * d.signum();
                vel[axis] *= (1. - 3.2 * dt).max(0.);
                if allowed < d.abs() * 0.95 {
                    vel[axis] = 0.;
                }
            }
            vel[1] -= 9.81 * dt;
            let dy = vel[1] * dt;
            let origin = add(add(c, off), [0., -half[1] + 0.09, 0.]);
            let floor = self.ray(origin, [0., -1., 0.], 0.09 - dy + 0.01, |t, id| {
                id != i
                    && t.layers & self.level.stage.player.body_mask != 0
                    && t.normal[1].abs() > 0.58
            });
            off[1] = if let Some((hit, _)) = floor {
                vel[1] = 0.;
                0.09 - hit
            } else {
                dy
            };
            let b = &mut self.bodies[i];
            b.shift = add(b.shift, off);
            b.velocity = vel;
            if dot(vel, vel) < 0.003 && floor.is_some() {
                b.awake = false;
                b.velocity = [0.; 3];
            }
        }
    }
}
