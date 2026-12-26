//! Window endpoints, durations, hiding triggers and the camera under each bed
//! are data from the PC scene. These are contextual game interactions, not free
//! teleportation: WindowJumping requires a clear pick ray on the dining window.
use super::*;
#[derive(Deserialize)]
pub(super) struct Window {
    inside: [f32; 4],
    outside: [f32; 4],
    out_seconds: f32,
    in_seconds: f32,
}
#[derive(Deserialize)]
pub(super) struct Zone {
    pub(super) name: String,
    #[serde(flatten)]
    bounds: Trigger,
    pub(super) camera: [f32; 4],
    outside: [f32; 4],
    cooldown: f32,
}
#[derive(Deserialize)]
pub(super) struct Trigger {
    inv: [[f32; 4]; 3],
    half: V,
}
impl Trigger {
    pub(super) fn touches(&self, p: V, half: f32, r: f32) -> bool {
        self.inv
            .iter()
            .zip(self.half)
            .map(|(row, h)| {
                let axis = [row[0], row[1], row[2]];
                let gap = ((dot(axis, p) + row[3]).abs() - h - row[1].abs() * (half - r)).max(0.);
                gap * gap / dot(axis, axis)
            })
            .sum::<f32>()
            <= r * r
    }
}
pub(super) struct Crossing {
    from: V,
    to: V,
    start: f32,
    turn: f32,
    t: f32,
    seconds: f32,
}
impl Game {
    fn anchor_feet(&self, a: [f32; 4]) -> V {
        let dest = [a[0], a[1] - self.level.stage.root_above_feet, a[2]];
        let floor = self.floor(dest, 1.1, 2.2).unwrap_or(dest[1]);
        [dest[0], floor, dest[2]]
    }
    pub(super) fn cross_window(&mut self) {
        if self.run.crossing.is_some() {
            return;
        }
        let w = &self.level.stage.window;
        let d = |a: [f32; 4]| (a[0] - self.feet[0]).hypot(a[2] - self.feet[2]);
        let out = d(w.inside) <= d(w.outside);
        let (a, time) = if out {
            (w.outside, w.out_seconds)
        } else {
            (w.inside, w.in_seconds)
        };
        self.run.crossing = Some(Crossing {
            from: self.feet,
            to: self.anchor_feet(a),
            start: self.yaw,
            turn: (a[3] - self.yaw + std::f32::consts::PI).rem_euclid(std::f32::consts::TAU)
                - std::f32::consts::PI,
            t: 0.,
            seconds: time,
        });
        self.run.revision += 1;
        self.target = None;
        self.crouched = false;
        self.stance_t = 0.;
        self.run.zone = None;
    }
    pub(super) fn traverse_tick(&mut self, dt: f32) -> bool {
        let Some(v) = &mut self.run.crossing else {
            return false;
        };
        v.t = (v.t + dt / v.seconds).min(1.);
        let k = v.t * v.t * (3. - 2. * v.t);
        self.feet = add(v.from, scale(sub(v.to, v.from), k));
        self.feet[1] += (std::f32::consts::PI * v.t).sin() * 0.64;
        self.yaw = v.start + v.turn * k;
        self.pitch *= 1. - k;
        if v.t >= 1. {
            self.feet = v.to;
            self.run.crossing = None;
            self.run.revision += 1;
            self.retarget()
        }
        true
    }
    pub(super) fn find_zone(&mut self) {
        // All four authored triggers are upright. Measure the gap from the
        // controller's vertical capsule segment to the oriented trigger box;
        // the player's center is above the low bed trigger while standing.
        let r = self.level.stage.player.radius;
        let half = self.body_height() * 0.5;
        let p = add(self.feet, [0., half, 0.]);
        let id = self
            .level
            .stage
            .zones
            .iter()
            .position(|z| z.bounds.touches(p, half, r));
        self.check_crawl_trigger(p, half, r);
        let mut noise = None;
        for (i, prop) in self.level.stage.props.iter().enumerate() {
            if prop
                .trigger
                .as_ref()
                .is_some_and(|t| !self.bodies[i].goal && t.touches(p, half, r))
            {
                let b = &mut self.bodies[i];
                b.goal = true;
                if prop.kick.is_some() {
                    b.awake = true;
                    b.kick_drive = true;
                    b.impact_pending = true;
                }
                noise = Some((
                    prop.pivot,
                    if prop.kind == "cellar_vent" {
                        "HouseVent"
                    } else {
                        "HouseHatch"
                    },
                ));
            }
        }
        if let Some((at, sound)) = noise {
            self.hear(at);
            self.run.sound = Some(sound)
        }
        if self.run.zone != id {
            self.run.zone = id;
            self.run.revision += 1
        }
    }
    pub(super) fn toggle_hide(&mut self) {
        if self.run.cooldown > 0. {
            return;
        }
        if let Some(i) = self.run.hiding.take() {
            let zone = &self.level.stage.zones[i];
            self.feet = self.anchor_feet(zone.outside);
            self.yaw = zone.outside[3];
            self.pitch = 0.;
            self.run.cooldown = zone.cooldown;
            self.run.revision += 1;
            self.find_zone();
            self.retarget();
        } else if let Some(i) = self.run.zone {
            if self.run.chasing && self.run.seen {
                self.run.word("She can see me.");
                return;
            }
            let z = &self.level.stage.zones[i];
            self.run.hiding = Some(i);
            self.yaw = z.camera[3];
            self.pitch = 0.;
            self.target = None;
            self.run.cooldown = z.cooldown;
            self.run.revision += 1;
        }
    }
}
