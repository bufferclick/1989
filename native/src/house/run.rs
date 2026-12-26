//! One persistent house run. Scene objects own their own transform/state, so a
//! hinge rotates its collision mesh as well as its texture, and picking up an
//! item removes the actual world instance, not just a HUD label.
use super::*;
use crate::profile::Profile;
#[derive(Deserialize)]
pub struct Granny {
    pub prop: usize,
    pub spawns: Vec<V>,
    pub waypoints: Vec<V>,
    pub eye: f32,
    pub fov: f32,
    pub range_sq: f32,
    pub lost: f32,
    pub search: f32,
    pub capture: f32,
    pub period: f32,
    pub frames: u32,
}
#[derive(Default, Clone, Copy, Debug, PartialEq, Eq)]
pub enum Outcome {
    #[default]
    Dawn,
    Playing,
    Caught,
    Escaped,
    GameOver,
}
#[derive(Clone, Copy, Debug)]
pub struct RunConfig {
    pub difficulty: usize,
    pub version: usize,
    pub extra_locks: bool,
    pub extras: bool,
    pub preset: usize,
    pub granny: bool,
    pub dark: bool,
    pub seed: u32,
}
impl Default for RunConfig {
    fn default() -> Self {
        Self::profile(&Profile::default(), 1, 0)
    }
}
impl RunConfig {
    pub fn profile(p: &Profile, entropy: u32, run_index: u32) -> Self {
        let seed = if p.on("Option_RandomSeed") {
            entropy
        } else {
            p.seed as u32
        };
        let id = p.val("PresetSlider") as usize;
        Self {
            difficulty: p.val("DiffSlider") as usize,
            version: p.val("VersionSlider") as usize,
            extra_locks: p.on("Option_ExtraLocks"),
            extras: p.on("Option_NewStuff"),
            preset: match id {
                0 => run_index as usize % 5,
                1..=5 => id - 1,
                _ => seed as usize % 5,
            },
            granny: p.on("Option_Granny"),
            dark: p.on("Option_Dark"),
            seed,
        }
    }
}
#[derive(Default)]
pub struct Run {
    pub phase: Outcome,
    pub day: u32,
    pub plank: u8,
    pub locks: u32,
    pub required: u32,
    pub pose: i32,
    pub(super) crossing: Option<traversal::Crossing>,
    pub(super) hiding: Option<usize>,
    pub(super) zone: Option<usize>,
    pub(super) cooldown: f32,
    pub notice: String,
    pub sound: Option<&'static str>,
    pub config: RunConfig,
    pub revision: u64,
    phase_left: f32,
    note_left: f32,
    rng: u32,
    path: Vec<V>,
    waypoint: usize,
    replan: f32,
    vision_in: f32,
    pub(super) seen: bool,
    pub chasing: bool,
    lost: f32,
    last_seen: V,
    investigate: Option<V>,
    wait: f32,
    walk_phase: f32,
    pub agent: V,
    pub agent_yaw: f32,
    screws: usize,
    pub(super) mechanisms: mechanisms::Mechanisms,
    pub(super) rack: cabinet::Rack,
    pub(super) opened: Vec<bool>,
    pub(super) drawer_items: Vec<Option<usize>>,
}
impl Run {
    pub fn playing(&self) -> bool {
        self.phase == Outcome::Playing
    }
    pub fn terminal(&self) -> bool {
        matches!(self.phase, Outcome::Escaped | Outcome::GameOver)
    }
    pub(super) fn word(&mut self, s: &str) {
        self.notice = s.into();
        self.note_left = 1.9;
        self.revision += 1
    }
    fn random(&mut self) -> usize {
        self.rng = self.rng.wrapping_mul(1664525).wrapping_add(1013904223);
        (self.rng >> 8) as usize
    }
}
impl Game {
    pub fn begin(&mut self, cfg: RunConfig) {
        self.run = Run {
            day: 1,
            config: cfg,
            required: pc::required_locks(cfg.extra_locks, cfg.version, cfg.difficulty),
            rng: cfg.seed,
            opened: vec![false; self.bodies.len()],
            drawer_items: vec![None; self.bodies.len()],
            ..Default::default()
        };
        self.seconds = 0.;
        self.bodies.fill(Body::default());
        for (i, p) in self.level.stage.props.iter().enumerate() {
            let b = &mut self.bodies[i];
            b.axis = p.open_axis;
            if !p.spawn.is_empty() {
                let slot = cfg.preset % 5 * 2 + usize::from(cfg.extras);
                b.shift = sub(p.spawn[slot], p.pivot);
                let [x, y, z, a] = p.spawn_turn[slot];
                b.axis = [x, y, z];
                b.angle = a;
            }
            // MicroDoor is placed slightly ajar in level1. Its clip begins
            // playing at the touch, not on scene load.
            if !p.frames.is_empty() && p.kind != "microwave" {
                b.sample(&p.frames, 0.);
            }
            b.hidden = p.starts_hidden
                || matches!(p.kind.as_str(), "unlocked" | "crank")
                || (p.bit != 0 && p.bit & self.run.required == 0)
                || (p.kind == "item"
                    && matches!(p.item_id, Some(3 | 11))
                    && self.run.required & if p.item_id == Some(3) { 16 } else { 8 } == 0);
        }
        // Associate authored drawer contents before play. Moving the drawer also moves
        // a still-contained pickup; dropping it later must detach it from that drawer.
        for (i, p) in self.level.stage.props.iter().enumerate() {
            if p.kind != "item" {
                continue;
            }
            let at = add(p.pivot, self.bodies[i].shift);
            self.run.drawer_items[i] = self
                .level
                .stage
                .props
                .iter()
                .enumerate()
                .filter(|(_, q)| matches!(q.kind.as_str(), "drawer" | "bucket"))
                .find(|(_, q)| {
                    let d = sub(at, q.pivot);
                    dot(d, d)
                        < if q.kind == "bucket" {
                            1.4 * 1.4
                        } else {
                            0.82 * 0.82
                        }
                })
                .map(|(id, _)| id)
        }
        self.init_mechanisms();
        self.init_cabinet();
        self.sync_colliders();
        self.start_day();
    }
    fn start_day(&mut self) {
        self.run.hiding = None;
        self.run.crossing = None;
        self.run.zone = None;
        self.run.cooldown = 0.;
        self.reset_player();
        let g = &self.level.stage.granny;
        self.run.phase = Outcome::Dawn;
        self.run.sound = Some("HouseDay");
        self.run.phase_left = if self.run.day == 1 { 16. } else { 18. };
        self.run.revision += 1;
        self.run.notice.clear();
        self.run.note_left = 0.;
        self.run.seen = false;
        self.run.chasing = false;
        self.run.lost = 0.;
        self.run.investigate = None;
        self.run.path.clear();
        self.run.replan = 0.;
        self.run.vision_in = 0.;
        self.run.wait = 0.;
        let i = self.run.random() % g.spawns.len();
        self.run.agent = self.level.stage.nav.nearest(g.spawns[i]).1;
        self.run.agent_yaw = 0.;
        self.run.pose = 0;
        self.bodies[g.prop] = Body {
            shift: sub(self.run.agent, self.level.stage.props[g.prop].pivot),
            hidden: !self.run.config.granny,
            ..Default::default()
        };
        for (i, p) in self.level.stage.props.iter().enumerate() {
            if matches!(p.kind.as_str(), "door" | "drawer") {
                self.bodies[i].goal = false;
            }
        }
    }
    pub fn skip_title(&mut self) {
        if self.run.phase == Outcome::Dawn {
            self.run.phase = Outcome::Playing;
            self.run.phase_left = 0.;
            self.run.revision += 1;
        }
    }
    pub(super) fn tick_run(&mut self, dt: f32) -> bool {
        match self.run.phase {
            Outcome::Dawn => {
                self.run.phase_left -= dt;
                if self.run.phase_left <= 0. {
                    self.skip_title()
                }
                return false;
            }
            Outcome::Caught => {
                self.run.phase_left -= dt;
                if self.run.phase_left <= 0. {
                    let (day, end) = pc::advance_day(self.run.day, false);
                    self.run.day = day;
                    if end {
                        self.run.phase = Outcome::GameOver;
                        self.run.revision += 1;
                    } else {
                        self.start_day()
                    }
                }
                return false;
            }
            Outcome::Escaped | Outcome::GameOver => return false,
            Outcome::Playing => {}
        }
        self.run.cooldown = (self.run.cooldown - dt).max(0.);
        if self.run.note_left > 0. {
            self.run.note_left -= dt;
            if self.run.note_left <= 0. {
                self.run.notice.clear();
                self.run.revision += 1
            }
        }
        for (i, p) in self.level.stage.props.iter().enumerate() {
            let b = &mut self.bodies[i];
            if p.kick.is_some() {
                continue;
            } // released Rigidbody; integrated by the loose-body solver
            let target = if b.goal { 1. } else { 0. };
            if (b.open - target).abs() < 0.0001 {
                continue;
            }
            let was = b.shift;
            b.open = target
                + (b.open - target).signum()
                    * ((b.open - target).abs() - dt / p.seconds.max(0.05)).max(0.);
            let k = if p.kind == "bucket" {
                b.open
            } else {
                b.open * b.open * (3. - 2. * b.open)
            };
            b.angle = p.open_angle * k;
            b.shift = scale(p.open_shift, k);
            if !p.frames.is_empty() {
                b.sample(&p.frames, b.open * p.seconds)
            }
            let d = sub(b.shift, was);
            if matches!(p.kind.as_str(), "drawer" | "bucket") {
                for (id, drawer) in self.run.drawer_items.iter().enumerate() {
                    if *drawer == Some(i) {
                        self.bodies[id].shift = add(self.bodies[id].shift, d)
                    }
                }
            }
        }
        self.tick_mechanisms(dt);
        self.tick_cabinet(dt);
        self.sync_colliders();
        self.tick_loose(dt);
        if self.run.config.granny {
            self.tick_granny(dt)
        }
        self.run.playing()
    }
    pub(super) fn hear(&mut self, where_: V) {
        if self.run.config.granny && !self.run.chasing {
            self.run.investigate = Some(where_);
            self.run.wait = 0.;
            self.run.replan = 0.;
            self.run.path.clear()
        }
    }
    fn see_player(&self) -> bool {
        let g = &self.level.stage.granny;
        if self.run.hiding.is_some() || self.run.crossing.is_some() {
            return false;
        }
        let eye = add(self.run.agent, [0., g.eye, 0.]);
        let v = sub(self.eye(), eye);
        let d2 = dot(v, v);
        if d2 >= g.range_sq || d2 < 1e-8 {
            return false;
        }
        let (s, c) = self.run.agent_yaw.sin_cos();
        let z = s * v[0] + c * v[2];
        let x = c * v[0] - s * v[2];
        let t = (g.fov.to_radians() * 0.5).tan();
        if z <= 0. || x.abs() > t * z * 1.7778 || v[1].abs() > t * z {
            return false;
        }
        let len = d2.sqrt();
        self.ray(eye, scale(v, 1. / len), len, |_, _| true)
            .is_none()
    }
    fn tick_granny(&mut self, dt: f32) {
        let g = &self.level.stage.granny;
        self.run.vision_in -= dt;
        if self.run.vision_in <= 0. {
            self.run.vision_in = 0.10;
            self.run.seen = self.see_player();
            if self.run.seen {
                self.run.last_seen = self.feet;
                if !self.run.chasing {
                    self.run.path.clear();
                    self.run.replan = 0.;
                    self.run.chasing = true;
                    self.run.sound = Some("HouseSpotted");
                    self.run.investigate = None;
                    self.run.wait = 0.;
                }
            }
        }
        if self.run.chasing {
            let (a, t) = pc::chase(self.run.seen, self.run.lost, g.lost, dt);
            self.run.lost = t;
            if a == 2 {
                self.run.chasing = false;
                self.run.investigate = Some(self.run.last_seen);
                self.run.path.clear();
                self.run.replan = 0.;
            }
        }
        self.run.replan -= dt;
        self.run.wait = (self.run.wait - dt).max(0.);
        if (self.run.chasing || self.run.path.is_empty() && self.run.wait <= 0.)
            && self.run.replan <= 0.
        {
            let target = if self.run.chasing {
                self.run.last_seen
            } else if let Some(q) = self.run.investigate {
                q
            } else {
                let n = g.waypoints.len();
                self.run.waypoint =
                    (self.run.waypoint + 1 + self.run.random() % n.saturating_sub(1).max(1)) % n;
                g.waypoints[self.run.waypoint]
            };
            self.run.path = self.level.stage.nav.route(self.run.agent, target);
            self.run.path.reverse();
            self.run.replan = if self.run.chasing { 0.35 } else { 0.7 };
        }
        let (walk, run) = pc::enemy_speeds(self.run.config.difficulty);
        let speed = if self.run.chasing { run } else { walk };
        let mut travel = dt * speed;
        let from = self.run.agent;
        while let Some(to) = self.run.path.last().copied() {
            let delta = sub(to, self.run.agent);
            let len = dot(delta, delta).sqrt();
            if len > travel {
                self.run.agent = add(self.run.agent, scale(delta, travel / len));
                break;
            }
            self.run.agent = to;
            self.run.path.pop();
            travel -= len;
            if self.run.path.is_empty() {
                self.run.wait = if self.run.investigate.take().is_some() {
                    g.search
                } else {
                    0.35
                }
            }
        }
        let v = sub(self.run.agent, from);
        if v[0].hypot(v[2]) > 1e-5 {
            let want = v[0].atan2(v[2]);
            let delta = (want - self.run.agent_yaw + std::f32::consts::PI)
                .rem_euclid(std::f32::consts::TAU)
                - std::f32::consts::PI;
            let max = 300f32.to_radians() * dt;
            self.run.agent_yaw += delta.clamp(-max, max);
            self.run.walk_phase =
                (self.run.walk_phase + dt * if self.run.chasing { 1.2 } else { 1.15 }) % g.period;
            self.run.pose = 1 + (self.run.walk_phase / g.period * g.frames as f32) as i32;
            // The original baked surface crosses inner door openings. Open the corresponding
            // leaf rather than walking behind a closed, visibly solid mesh.
            for (i, p) in self.level.stage.props.iter().enumerate() {
                if p.kind == "door" && p.needs == 0 {
                    let v = sub(self.run.agent, p.pivot);
                    if dot(v, v) < 4.5 * 4.5 {
                        self.bodies[i].goal = true;
                    }
                }
            }
        } else {
            self.run.pose = 0;
        }
        self.bodies[g.prop].angle = self.run.agent_yaw;
        self.bodies[g.prop].shift = sub(self.run.agent, self.level.stage.props[g.prop].pivot);
        self.sync_collider(g.prop);
        let g = &self.level.stage.granny;
        let d = sub(self.feet, self.run.agent);
        if self.run.chasing
            && self.run.seen
            && d[1].abs() < 2.3
            && dot(d, d) <= g.capture * g.capture
            && self.see_player()
        {
            self.drop_held();
            self.run.phase = Outcome::Caught;
            self.run.phase_left = 1.6;
            self.run.revision += 1;
            self.target = None;
        }
    }
    pub(super) fn interact(&mut self, i: usize) {
        let p = &self.level.stage.props[i];
        let held = self
            .held
            .and_then(|id| self.level.stage.props[id].item_id)
            .unwrap_or(0);
        if p.needs != 0 && p.needs != held && !self.run.opened[i] {
            let name = self
                .level
                .stage
                .props
                .iter()
                .find(|q| q.item_id == Some(p.needs))
                .map(|p| p.name.as_str())
                .unwrap_or("key");
            self.run
                .word(&format!("I need the {}.", name.to_lowercase()));
            return;
        }
        if self.cabinet_interaction(i) || self.use_mechanism(i, held) {
            return;
        }
        let p = &self.level.stage.props[i];
        let kind = p.kind.as_str();
        match kind {
            "nailed_board" if !self.run.opened[i] => {
                // PlankFall.BreakPlank releases the Rigidbody, plays BreakSound
                // and changes the same object to BrokePlank on the Item layer.
                // The first press neither consumes the hammer nor grants a board.
                self.run.opened[i] = true;
                self.bodies[i].root_layer = 1 << 3;
                self.bodies[i].awake = true;
                self.bodies[i].impact_pending = true;
                self.run.sound = Some("HousePlank");
            }
            "passenger_door" if !self.run.opened[i] => {
                self.run.opened[i] = true;
                let b = &mut self.bodies[i];
                b.awake = true;
                b.impact_pending = true;
                b.root_layer = 1 << 9; // DoorRay.Awake resolves the Door layer
                self.run.sound = Some("HouseCarDoor");
            }
            "glove_lid" | "microwave" if !self.run.opened[i] => {
                self.run.opened[i] = true;
                self.bodies[i].goal = true;
                if let Some(at) = p.open_noise {
                    self.hear(at);
                } else if kind == "glove_lid" {
                    self.run.sound = Some("HouseGlove");
                }
            }
            "door" | "safe" | "drawer" => {
                if (self.bodies[i].open > 0.001) && (self.bodies[i].open < 0.999) {
                    return;
                }
                self.run.opened[i] = true;
                self.bodies[i].goal = !self.bodies[i].goal;
                self.run.sound = Some(if kind == "drawer" {
                    "HouseDrawer"
                } else if self.bodies[i].goal {
                    "HouseDoor"
                } else {
                    "HouseClose"
                });
            }
            "bolt" => {
                self.bodies[i].hidden = true;
                self.run.sound = Some("HouseScrew");
                let group = p.group;
                if self
                    .level
                    .stage
                    .props
                    .iter()
                    .enumerate()
                    .all(|(id, q)| q.kind != "bolt" || q.group != group || self.bodies[id].hidden)
                {
                    for (id, q) in self.level.stage.props.iter().enumerate() {
                        if q.kind == "plate" && q.group == group {
                            self.bodies[id].hidden = true;
                        }
                    }
                    self.run.word("Cover released.");
                }
            }
            "plate" => self.run.word("I need to remove the screws."),
            "fan_wire" => {
                self.bodies[i].hidden = true;
                for (id, p) in self.level.stage.props.iter().enumerate() {
                    if p.kind == "fan" {
                        self.bodies[id].hidden = true;
                    }
                }
                self.run.word("The fan has stopped.");
            }
            "window" => {
                self.bodies[i].open = 0.;
                self.bodies[i].goal = true;
                self.cross_window()
            }
            "cover" => {
                self.bodies[i].hidden = true;
                self.hear(p.pivot);
                self.run.word("Fuse box open.");
            }
            "winch" => {
                self.bodies[i].hidden = true;
                self.held = None;
                for (j, q) in self.level.stage.props.iter().enumerate() {
                    if q.kind == "crank" {
                        self.bodies[j].hidden = false
                    }
                }
                self.run.word("Winch handle fitted.");
            }
            "crank" => {
                for (j, q) in self.level.stage.props.iter().enumerate() {
                    if q.kind == "bucket" {
                        self.bodies[j].goal = true
                    }
                }
                self.run.word("Raising the bucket.");
            }
            "plank" => {
                self.run.sound = Some("HousePlank"); // HandlePuzzles.SmashPlank
                self.run.plank = (self.run.plank + 1).min(2);
                self.bodies[i].hidden = self.run.plank == 2;
                self.run.word(if self.run.plank == 1 {
                    "One more nail."
                } else {
                    "Plank removed."
                });
                self.hear(p.pivot)
            }
            "lock" => {
                let bit = p.bit;
                self.run.locks |= bit;
                self.bodies[i].hidden = true;
                for (id, q) in self.level.stage.props.iter().enumerate() {
                    if q.kind == "unlocked" && q.bit == bit {
                        self.bodies[id].hidden = false
                    }
                }
                if bit == 16 {
                    self.held = None
                }
                self.run.sound = Some("HouseCode");
                self.run.word("Unlocked.");
            }
            "screw" => {
                self.run.sound = Some("HouseScrew");
                self.run.screws += 1;
                self.bodies[i].hidden = true;
            }
            "panel" => {
                if self.run.screws >= 4 {
                    self.bodies[i].hidden = true
                } else {
                    self.run.word("The panel is still screwed shut.")
                }
            }
            "lever" => {
                if self.run.screws >= 4 {
                    self.run.locks |= 32;
                    for (id, q) in self.level.stage.props.iter().enumerate() {
                        if q.bit == 32 {
                            self.bodies[id].hidden = true
                        }
                    }
                    self.run.sound = Some("HouseCode");
                    self.run.word("Unlocked.");
                }
            }
            "exit" => match pc::exit(
                held == 16,
                self.run.plank == 2 && self.run.locks & self.run.required == self.run.required,
            ) {
                pc::Exit::Escape => {
                    self.run.phase = Outcome::Escaped;
                    self.run.sound = Some("HouseUnlock");
                    self.run.revision += 1;
                    self.target = None;
                }
                pc::Exit::Locked => self.run.word("There are still locks on this door."),
                pc::Exit::NeedKey => self.run.word("I need the master key."),
            },
            _ => {}
        }
    }
}
