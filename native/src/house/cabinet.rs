//! The cabinet, screwdriver tin and steel latch in the PC room. A dart is a
//! scene instance, not a button that unlocks the object under the crosshair.
//! It can leave the cabinet only once, and its first contact can be a wall.
use super::*;

#[derive(Deserialize)]
pub(super) struct Cabinet {
    pub(super) door: usize,
    pub(super) bow: usize,
    pub(super) tin: usize,
    pub(super) driver: usize,
    steel: usize,
    target: usize,
    latch: usize,
    darts: [usize; 3],
    axes: [V; 3],
    offset: V,
    speed: f32,
    gravity: f32,
    drag: f32,
    mask: u32,
}
impl Cabinet {
    pub(super) fn valid(&self, p: &[Prop]) -> bool {
        [
            self.door,
            self.bow,
            self.tin,
            self.driver,
            self.steel,
            self.target,
            self.latch,
        ]
        .into_iter()
        .chain(self.darts)
        .all(|i| i > 0 && i < p.len())
            && self.speed > 0.
            && self.mask != 0
    }
}
struct Flight {
    id: usize,
    at: V,
    velocity: V,
    age: f32,
}
#[derive(Default)]
pub(super) struct Rack {
    loaded: Option<usize>,
    flight: Vec<Flight>,
}
impl Game {
    pub(super) fn init_cabinet(&mut self) {
        let c = &self.level.stage.cabinet;
        for i in std::iter::once(c.bow).chain(c.darts) {
            self.bodies[i].inactive_root = true;
        }
    }
    pub(super) fn charged(&self) -> bool {
        self.run.rack.loaded.is_some()
    }
    pub(super) fn tin_or_plate(&self, i: usize) -> bool {
        let c = &self.level.stage.cabinet;
        i == c.target || i == c.tin || i == c.driver && self.bodies[i].root_layer == 0
    }
    pub(super) fn rack_aim(&self, o: V, d: V, reach: f32) -> Option<usize> {
        let c = &self.level.stage.cabinet;
        if self.held != Some(c.bow) || !self.charged() {
            return None;
        }
        self.ray(o, d, reach, |t, _| t.layers & c.mask != 0)
            .and_then(|(_, i)| self.tin_or_plate(i).then_some(i))
    }
    pub(super) fn cabinet_interaction(&mut self, i: usize) -> bool {
        let c = &self.level.stage.cabinet;
        if i == c.door {
            if !self.run.opened[i] {
                self.held = None;
                self.run.opened[i] = true;
                self.bodies[i].goal = true;
                for id in std::iter::once(c.bow).chain(c.darts) {
                    self.bodies[id].inactive_root = false;
                }
                self.run.sound = Some("HouseUnlock");
            }
        } else if i == c.bow {
            if self.run.opened[c.door] {
                self.drop_held();
                self.held = Some(i);
                self.bodies[i].hidden = true;
                self.bodies[i].awake = false;
                self.bodies[i].impact_pending = false;
                self.run.sound = Some("HouseCabinetPickup");
            }
        } else if c.darts.contains(&i) {
            if self.held != Some(c.bow) {
                self.run.word("I need the crossbow.");
            } else if self.charged() {
                self.run.word("Already loaded.");
            } else if self.run.opened[c.door] && !self.run.rack.flight.iter().any(|f| f.id == i) {
                self.bodies[i].hidden = true;
                self.run.rack.loaded = Some(i);
                self.run.sound = Some("HouseCabinetLoad");
                self.run.word("Loaded.");
            }
        } else if i == c.steel {
            if self.run.opened[i] {
                self.bodies[i].goal = !self.bodies[i].goal;
                self.run.sound = Some("HouseDoor");
            } else {
                self.run.word("The steel door is locked.");
            }
        } else {
            return false;
        }
        true
    }
    fn start_flight(&self, id: usize, eye: V, fwd: V, yaw: f32) -> Flight {
        let c = &self.level.stage.cabinet;
        let right = [yaw.cos(), 0., -yaw.sin()];
        let up = cross(fwd, right);
        let [x, y, z] = c.offset;
        let offset = add(add(scale(right, x), scale(up, y)), scale(fwd, z));
        let len = dot(offset, offset).sqrt();
        let dir = scale(offset, 1. / len);
        let at = add(
            eye,
            scale(
                dir,
                self.ray(eye, dir, len, |t, _| t.layers & c.mask != 0)
                    .map_or(len, |(hit, _)| (hit - 0.012).max(0.)),
            ),
        );
        Flight {
            id,
            at,
            velocity: scale(fwd, c.speed),
            age: 0.,
        }
    }
    pub(super) fn release_dart(&mut self) {
        let c = &self.level.stage.cabinet;
        let Some(i) = self.run.rack.loaded.take() else {
            self.run.word("I need a dart.");
            return;
        };
        let fwd = self.forward();
        let flight = self.start_flight(i, self.eye(), fwd, self.yaw);
        let axis = c.axes[c.darts.iter().position(|&j| j == i).unwrap()];
        let turn = cross(axis, fwd);
        let sin = dot(turn, turn).sqrt();
        let body = &mut self.bodies[i];
        body.axis = if sin > 1e-5 {
            scale(turn, 1. / sin)
        } else {
            [self.yaw.cos(), 0., -self.yaw.sin()]
        };
        body.angle = sin.atan2(dot(axis, fwd));
        body.shift = sub(flight.at, self.level.stage.props[i].pivot);
        body.hidden = false;
        body.root_layer = 1 << 16;
        self.run.rack.flight.push(flight);
        self.run.sound = Some("HouseCabinetUse");
        self.sync_collider(i);
    }
    fn dart_contact(&mut self, id: usize, v: V) {
        let c = &self.level.stage.cabinet;
        if (id == c.tin || id == c.driver) && !self.run.opened[c.tin] {
            // ScrewdriverCan.OnCollisionEnter / ScrewDart.ApplyKnock: change
            // the screwdriver to Item and the tin to Default on the first hit.
            self.run.opened[c.tin] = true;
            self.bodies[c.tin].root_layer = 1;
            self.bodies[c.driver].root_layer = 1 << 3;
            // A damped contact impulse in the lightweight room solver; this
            // does not reproduce PhysX angular dynamics. Both bodies settle
            // against the room instead of spawning the tool beside the player.
            for j in [c.tin, c.driver] {
                self.bodies[j].awake = true;
                self.bodies[j].velocity = scale(v, 0.12);
            }
            self.run.sound = Some("HouseCan");
            self.run.word("The screwdriver is loose.");
        } else if id == c.target && !self.run.opened[c.steel] {
            self.run.opened[c.steel] = true;
            self.bodies[c.target].goal = true;
            self.bodies[c.latch].goal = true;
            self.run.sound = Some("HouseTarget");
            self.run.word("The steel door is unlocked.");
        }
    }
    fn move_flight(&self, f: &mut Flight, dt: f32) -> Option<usize> {
        let c = &self.level.stage.cabinet;
        f.age += dt;
        f.velocity[1] += c.gravity * dt;
        f.velocity = scale(f.velocity, 1. / (1. + dt * c.drag));
        let d = scale(f.velocity, dt);
        let len = dot(d, d).sqrt();
        if len < 1e-7 {
            return None;
        }
        let dir = scale(d, 1. / len);
        let hit = self.ray(f.at, dir, len, |t, i| i != f.id && t.layers & c.mask != 0);
        f.at = add(
            f.at,
            scale(dir, hit.map_or(len, |(h, _)| (h - 0.006).max(0.))),
        );
        hit.map(|(_, id)| id)
    }
    // Inspection only for the host input driver. Find a view of a distant
    // puzzle plate with the same room collision and tick used by the scene.
    #[cfg(test)]
    pub(super) fn flight_view(&self, eye: V, point: V, target: usize) -> Option<V> {
        let id = self.run.rack.loaded?;
        let c = &self.level.stage.cabinet;
        let d = sub(point, eye);
        let dist = dot(d, d).sqrt();
        if dist < 0.1
            || dist > 22.
            || self
                .ray(eye, scale(d, 1. / dist), dist + 0.28, |t, _| {
                    t.layers & c.mask != 0
                })
                .map(|h| h.1)
                != Some(target)
        {
            return None;
        }
        for y in 0..28 {
            let at = add(point, [0., y as f32 * 0.09, 0.]);
            let d = sub(at, eye);
            let mut f =
                self.start_flight(id, eye, scale(d, 1. / dot(d, d).sqrt()), d[0].atan2(d[2]));
            for _ in 0..72 {
                if let Some(hit) = self.move_flight(&mut f, 1. / 60.) {
                    if hit == target {
                        return Some(at);
                    }
                    break;
                }
            }
        }
        None
    }
    pub(super) fn tick_cabinet(&mut self, dt: f32) {
        let mut flight = std::mem::take(&mut self.run.rack.flight);
        flight.retain_mut(|f| {
            let hit = self.move_flight(f, dt);
            self.bodies[f.id].shift = sub(f.at, self.level.stage.props[f.id].pivot);
            self.sync_collider(f.id);
            if let Some(i) = hit {
                self.dart_contact(i, f.velocity);
                self.hear(f.at);
                false
            } else if f.age > 15. {
                self.bodies[f.id].hidden = true;
                false
            } else {
                true
            }
        });
        self.run.rack.flight = flight;
        // The target and latch have their own clips, but their carrier is the
        // steel door. Compose from the local sample, never accumulate a hinge.
        let c = &self.level.stage.cabinet;
        let parent = self.bodies[c.steel];
        if parent.open > 0. || self.run.opened[c.steel] {
            for id in [c.latch, c.target] {
                let p = &self.level.stage.props[id];
                let b = &mut self.bodies[id];
                b.sample(&p.frames, b.open * p.seconds);
                b.shift = sub(
                    parent.transform(add(p.pivot, b.shift), self.level.stage.props[c.steel].pivot),
                    p.pivot,
                );
                let (s, w) = (parent.angle * 0.5).sin_cos();
                let (s2, w2) = (b.angle * 0.5).sin_cos();
                let v = scale(parent.axis, s);
                let v2 = scale(b.axis, s2);
                let axis = add(add(scale(v, w2), scale(v2, w)), cross(v, v2));
                let sn = dot(axis, axis).sqrt();
                b.axis = if sn > 1e-6 {
                    scale(axis, 1. / sn)
                } else {
                    up()
                };
                b.angle = 2. * sn.atan2(w * w2 - dot(v, v2));
            }
        }
    }
}
