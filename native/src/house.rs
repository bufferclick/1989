//! First playable systems reconstructed from the PC release. Native Windows code
//! is never loaded. Level measurements, pivots, colliders and starting values are
//! compiled by tools/stage_level.py from serialized level1, not a hand-made map.
use crate::{controls::Button, pc_rules as pc};
use serde::Deserialize;
use std::collections::HashMap;
use std::time::Instant;

mod broadphase;
mod cabinet;
mod loose;
mod mechanisms;
pub mod navigation;
mod run;
mod traversal;
mod view;
pub use run::{Outcome, RunConfig};
pub(crate) use view::UNIFORM_FLOATS;
pub const MAX_PROPS: usize = 192;
type V = [f32; 3];
fn add(a: V, b: V) -> V {
    std::array::from_fn(|i| a[i] + b[i])
}
fn sub(a: V, b: V) -> V {
    std::array::from_fn(|i| a[i] - b[i])
}
fn scale(a: V, s: f32) -> V {
    a.map(|v| v * s)
}
fn dot(a: V, b: V) -> f32 {
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}
fn cross(a: V, b: V) -> V {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}
#[derive(Deserialize)]
pub struct Draw(
    pub u32,
    pub u32,
    pub u32,
    pub usize,
    pub usize,
    pub f32,
    pub f32,
    pub f32,
    pub f32,
    pub i32,
);
#[derive(Deserialize)]
pub struct Prop {
    pub go: u32,
    pub name: String,
    pub kind: String,
    pub pivot: V,
    pub item_id: Option<i32>,
    #[serde(default)]
    slots: Vec<mechanisms::Slot>,
    melon_drop: Option<(V, [f32; 4])>,
    drop_offset: Option<V>,
    drop_turn: Option<[f32; 4]>,
    trigger: Option<traversal::Trigger>,
    kick: Option<[f32; 2]>,
    open_noise: Option<V>,
    #[serde(default)]
    pub spawn: Vec<V>,
    #[serde(default)]
    pub spawn_turn: Vec<[f32; 4]>,
    #[serde(default)]
    pub bit: u32,
    #[serde(default)]
    group: u32,
    #[serde(default)]
    pub needs: i32,
    #[serde(default)]
    starts_hidden: bool,
    #[serde(default)]
    frames: Vec<mechanisms::Frame>,
    #[serde(default)]
    pub open_angle: f32,
    #[serde(default = "up")]
    pub open_axis: V,
    #[serde(default)]
    pub open_shift: V,
    #[serde(default)]
    pub seconds: f32,
}
#[derive(Deserialize)]
pub struct Player {
    pub feet: V,
    pub yaw: f32,
    pub eye: f32,
    pub height: f32,
    crouch_height: f32,
    crouch_eye: f32,
    stance_seconds: f32,
    pub radius: f32,
    pub step: f32,
    pub skin: f32,
    pub slope_deg: f32,
    pub speed: f32,
    pub fall_speed: f32,
    pub pitch_limits: [f32; 2],
    pub reach: f32,
    drop_speed: f32,
    pick_mask: u32,
    body_mask: u32,
}
#[derive(Deserialize)]
pub struct Stage {
    pub format: u32,
    zones: Vec<traversal::Zone>,
    book: mechanisms::BookRoom,
    cabinet: cabinet::Cabinet,
    window: traversal::Window,
    root_above_feet: f32,
    pub nav: navigation::Nav,
    pub granny: run::Granny,
    pub page_count: usize,
    pub batches: Vec<Draw>,
    pub props: Vec<Prop>,
    pub player: Player,
    pub collision_triangles: usize,
}
pub struct Level {
    pub stage: Stage,
    pub verts: Vec<u8>,
    pub indices: Vec<u8>,
    physics: Physics,
}
#[derive(Clone, Copy)]
struct Triangle {
    v: [V; 3],
    normal: V,
    layers: u32,
    go: u32,
}
impl Triangle {
    fn new(v: [V; 3], tag: u32) -> Option<Self> {
        let n = cross(sub(v[1], v[0]), sub(v[2], v[0]));
        let len = dot(n, n).sqrt();
        (len > 1e-6).then(|| Self {
            v,
            normal: scale(n, 1. / len),
            layers: 1 << ((tag >> 8) & 31),
            go: tag >> 13,
        })
    }
    fn hit(self, o: V, d: V, limit: f32) -> Option<f32> {
        // Two-sided ray, finite segment; compare against static walls as well as items.
        let e1 = sub(self.v[1], self.v[0]);
        let e2 = sub(self.v[2], self.v[0]);
        let h = cross(d, e2);
        let det = dot(e1, h);
        if det.abs() < 1e-7 {
            return None;
        }
        let a = sub(o, self.v[0]);
        let u = dot(a, h) / det;
        if !(0.0..=1.).contains(&u) {
            return None;
        }
        let q = cross(a, e1);
        let v = dot(d, q) / det;
        if v < 0. || u + v > 1. {
            return None;
        }
        let dist = dot(e2, q) / det;
        (dist >= 0. && dist <= limit).then_some(dist)
    }
}
fn up() -> V {
    [0., 1., 0.]
}
#[derive(Clone, Copy)]
struct Bounds(V, V);
impl Bounds {
    fn of(points: impl Iterator<Item = V>) -> Self {
        let mut b = Self([f32::INFINITY; 3], [f32::NEG_INFINITY; 3]);
        for p in points {
            for j in 0..3 {
                b.0[j] = b.0[j].min(p[j]);
                b.1[j] = b.1[j].max(p[j])
            }
        }
        b
    }
    fn overlaps(&self, b: Self) -> bool {
        (0..3).all(|j| self.1[j] >= b.0[j] && self.0[j] <= b.1[j])
    }
}
struct Physics {
    extents: Vec<Bounds>,
    dynamic_spheres: Vec<(V, f32)>,
    local_bounds: Vec<Bounds>,
    tri: Vec<Triangle>,
    cells: HashMap<(i32, i32), Vec<usize>>,
    large: Vec<usize>,
    dynamic: Vec<Vec<Triangle>>,
}
const CELL: f32 = 2.;
fn cell(x: f32) -> i32 {
    (x / CELL).floor() as i32
}
impl Physics {
    fn decode(bytes: &[u8], n: usize, owners: usize) -> Result<Self, String> {
        if bytes.len() != 40 * n || n > 1_000_000 {
            return Err("Invalid level collision extent".into());
        }
        let mut geo = Self {
            tri: vec![],
            extents: vec![],
            dynamic_spheres: vec![],
            local_bounds: vec![],
            cells: Default::default(),
            large: vec![],
            dynamic: vec![vec![]; owners],
        };
        for row in bytes.chunks_exact(40) {
            let val = |i: usize| row[i * 4..i * 4 + 4].try_into().unwrap();
            let v: [V; 3] = std::array::from_fn(|i| {
                std::array::from_fn(|j| f32::from_le_bytes(val(3 * i + j)))
            });
            let tag = u32::from_le_bytes(val(9));
            let id = (tag & 255) as usize;
            if id >= owners || !v.iter().flatten().all(|f| f.is_finite() && f.abs() < 1e5) {
                return Err("Invalid PC collider".into());
            }
            let Some(t) = Triangle::new(v, tag) else {
                continue;
            };
            if id > 0 {
                geo.dynamic[id].push(t);
                continue;
            }
            let ext = |axis: usize| {
                (
                    cell(v.iter().map(|p| p[axis]).fold(f32::INFINITY, f32::min)),
                    cell(v.iter().map(|p| p[axis]).fold(f32::NEG_INFINITY, f32::max)),
                )
            };
            let (x0, x1) = ext(0);
            let (z0, z1) = ext(2);
            let i = geo.tri.len();
            geo.tri.push(t);
            geo.extents.push(Bounds::of(v.into_iter()));
            if (x1 - x0 + 1) as i64 * (z1 - z0 + 1) as i64 > 4096 {
                geo.large.push(i)
            } else {
                for x in x0..=x1 {
                    for z in z0..=z1 {
                        geo.cells.entry((x, z)).or_default().push(i)
                    }
                }
            }
        }
        geo.dynamic_spheres = geo
            .dynamic
            .iter()
            .map(|ts| {
                if ts.is_empty() {
                    return ([0.; 3], 0.);
                }
                let b = Bounds::of(ts.iter().flat_map(|t| t.v));
                let half = scale(sub(b.1, b.0), 0.5);
                (add(b.0, half), dot(half, half).sqrt())
            })
            .collect();
        geo.local_bounds = geo
            .dynamic
            .iter()
            .map(|ts| Bounds::of(ts.iter().flat_map(|t| t.v)))
            .collect();
        Ok(geo)
    }
    // Queries touch only cells intersecting the short swept path. Duplicate face visits
    // at cell boundaries are harmless (boolean/nearest-hit queries only).
    fn near(&self, p: V, q: V, r: f32, mut f: impl FnMut(Triangle)) {
        let span = Bounds::of([p, q].into_iter());
        for x in cell(p[0].min(q[0]) - r)..=cell(p[0].max(q[0]) + r) {
            for z in cell(p[2].min(q[2]) - r)..=cell(p[2].max(q[2]) + r) {
                if let Some(ids) = self.cells.get(&(x, z)) {
                    for &i in ids {
                        if self.extents[i].overlaps(span) {
                            f(self.tri[i])
                        }
                    }
                }
            }
        }
        for &i in &self.large {
            if self.extents[i].overlaps(span) {
                f(self.tri[i])
            }
        }
    }
}
impl Level {
    pub fn load(
        header: &[u8],
        verts: Vec<u8>,
        indices: Vec<u8>,
        collision: &[u8],
    ) -> Result<Self, String> {
        let mut s: Stage = serde_json::from_slice(header).map_err(|e| e.to_string())?;
        if s.format != 7
            || !s.cabinet.valid(&s.props)
            || !s.book.valid()
            || s.props.is_empty()
            || s.props.len() > MAX_PROPS
            || s.page_count == 0
            || s.page_count > 32
            || !verts.len().is_multiple_of(28)
            || !indices.len().is_multiple_of(2)
        {
            return Err("Invalid PC level header".into());
        }
        if s.props.iter().any(|p| {
            (!p.spawn.is_empty() && p.spawn.len() != 10)
                || p.spawn_turn.len() != p.spawn.len()
                || p.slots.len() != p.spawn.len()
        }) {
            return Err("Incomplete item preset table".into());
        }
        if s.props.iter().any(|p| {
            (p.kind == "kick") != p.kick.is_some()
                || p.kick.is_some_and(|values| {
                    values.into_iter().any(|v| !v.is_finite() || v <= 0.) || p.trigger.is_none()
                })
        }) {
            return Err("Invalid loose hatch body".into());
        }
        for b in &s.batches {
            let start = b.1 as usize * 2;
            let end = start + b.2 as usize * 2;
            if b.3 >= s.page_count
                || b.4 >= s.props.len()
                || end > indices.len()
                || indices[start..end].chunks_exact(2).any(|v| {
                    b.0 as usize + u16::from_le_bytes([v[0], v[1]]) as usize >= verts.len() / 28
                })
            {
                return Err("Invalid PC mesh indices".into());
            }
        }
        s.nav.prepare()?;
        if s.granny.prop >= s.props.len()
            || s.granny.spawns.is_empty()
            || s.granny.waypoints.is_empty()
        {
            return Err("Missing level1 agent/spawns".into());
        }
        let physics = Physics::decode(collision, s.collision_triangles, s.props.len())?;
        Ok(Self {
            stage: s,
            verts,
            indices,
            physics,
        })
    }
}
#[derive(Default, Clone, Copy)]
struct Body {
    root_layer: u32,
    inactive_root: bool,
    angle: f32,
    axis: V,
    shift: V,
    hidden: bool,
    velocity: V,
    awake: bool,
    impact_pending: bool,
    kick_drive: bool,
    open: f32,
    goal: bool,
}
impl Body {
    fn quaternion(&mut self, v: V, w: f32) {
        let n = dot(v, v).sqrt();
        self.axis = if n > 1e-6 { scale(v, 1. / n) } else { up() };
        self.angle = 2. * n.atan2(w);
    }
    fn rotate(self, v: V, inverse: bool) -> V {
        if self.angle == 0. {
            return v;
        }
        let (s, c) = (if inverse { -self.angle } else { self.angle }).sin_cos();
        let a = if self.axis == [0.; 3] {
            up()
        } else {
            self.axis
        };
        add(
            add(scale(v, c), scale(cross(a, v), s)),
            scale(a, dot(a, v) * (1. - c)),
        )
    }
    fn transform(self, v: V, p: V) -> V {
        if self.angle == 0. {
            return add(v, self.shift);
        }
        add(add(self.rotate(sub(v, p), false), p), self.shift)
    }
}
pub struct Game {
    pub level: Level,
    pub feet: V,
    pub yaw: f32,
    pub pitch: f32,
    pub crouched: bool,
    stance_t: f32,
    pub seconds: f32,
    pub timer: bool,
    pub info: bool,
    pub run: run::Run,
    pub target: Option<usize>,
    pub held: Option<usize>,
    pub last: Option<Instant>,
    bodies: Vec<Body>,
    broad: broadphase::Grid,
}
impl Game {
    pub fn new(level: Level) -> Self {
        let p = &level.stage.player;
        let feet = p.feet;
        let yaw = p.yaw;
        let count = level.stage.props.len();
        let mut g = Self {
            level,
            feet,
            yaw,
            pitch: 0.,
            crouched: false,
            stance_t: 0.,
            seconds: 0.,
            timer: false,
            info: false,
            run: Default::default(),
            target: None,
            held: None,
            last: None,
            bodies: vec![Body::default(); count],
            broad: broadphase::Grid::new(count),
        };
        g.begin(RunConfig::default());
        g
    }
    fn sync_collider(&mut self, i: usize) {
        self.broad.update(
            i,
            self.bodies[i],
            self.level.stage.props[i].pivot,
            self.level.physics.dynamic_spheres[i],
        );
    }
    fn sync_colliders(&mut self) {
        for i in 1..self.bodies.len() {
            self.sync_collider(i);
        }
    }
    fn reset_player(&mut self) {
        let p = &self.level.stage.player;
        self.feet = p.feet;
        self.yaw = p.yaw;
        self.pitch = 0.;
        self.crouched = false;
        self.stance_t = 0.;
        self.timer = false;
        self.info = false;
        self.last = None;
        self.target = None;
        self.held = None;
        self.retarget()
    }
    pub fn eye(&self) -> V {
        if let Some(i) = self.run.hiding {
            let a = self.level.stage.zones[i].camera;
            return [a[0], a[1], a[2]];
        }
        add(
            self.feet,
            [
                0.,
                self.posture(
                    self.level.stage.player.eye,
                    self.level.stage.player.crouch_eye,
                ),
                0.,
            ],
        )
    }
    fn posture(&self, tall: f32, low: f32) -> f32 {
        let f = self.stance_t;
        let k = f * f * (3. - 2. * f);
        tall + (low - tall) * k
    }
    fn body_height(&self) -> f32 {
        let p = &self.level.stage.player;
        if self.crouched {
            self.posture(p.height, p.crouch_height)
        } else {
            p.height
        }
    }
    fn can_stand_at(&self, feet: V) -> bool {
        let p = &self.level.stage.player;
        self.ray(
            add(feet, [0., p.crouch_eye, 0.]),
            up(),
            p.height - p.crouch_eye + p.skin,
            |t, _| t.layers & p.body_mask != 0,
        )
        .is_none()
    }
    pub fn shows(&self, b: Button) -> bool {
        match self.run.phase {
            Outcome::Dawn => matches!(b, Button::Pause | Button::Skip),
            Outcome::Playing if self.run.crossing.is_some() => b == Button::Pause,
            Outcome::Playing if self.run.hiding.is_some() => matches!(
                b,
                Button::Pause | Button::Secondary | Button::Timer | Button::Info
            ),
            Outcome::Playing => match b {
                Button::Skip => false,
                Button::Secondary => self.run.zone.is_some(),
                Button::Use | Button::Drop => self.held.is_some(),
                _ => true,
            },
            Outcome::Caught => b == Button::Pause,
            _ => false,
        }
    }
    pub fn forward(&self) -> V {
        let (s, c) = self.yaw.sin_cos();
        let (up, flat) = self.pitch.sin_cos();
        [s * flat, up, c * flat]
    }
    pub fn look(&mut self, delta: [f32; 2], sensitivity: f32) {
        let [lo, hi] = self.level.stage.player.pitch_limits;
        // Normalize touch travel into PC look axes, retaining linear sensitivity and pitch clamp.
        let (turn, pitch) = pc::look(
            self.pitch,
            delta[0],
            delta[1],
            2.5 * sensitivity,
            lo.to_radians(),
            hi.to_radians(),
        );
        self.yaw = (self.yaw + turn) % std::f32::consts::TAU;
        self.pitch = pitch;
        self.retarget();
    }
    fn ray(
        &self,
        o: V,
        d: V,
        dist: f32,
        filter: impl Fn(Triangle, usize) -> bool,
    ) -> Option<(f32, usize)> {
        self.cast(o, d, dist, filter)
            .map(|(distance, owner, _)| (distance, owner))
    }
    fn cast(
        &self,
        o: V,
        d: V,
        dist: f32,
        filter: impl Fn(Triangle, usize) -> bool,
    ) -> Option<(f32, usize, u32)> {
        let mut best = dist;
        let mut who = None;
        let geo = &self.level.physics;
        let end = add(o, scale(d, dist));
        geo.near(o, end, 0., |t| {
            if filter(t, 0) {
                if let Some(hit) = t.hit(o, d, best) {
                    best = hit;
                    who = Some((0, t.go))
                }
            }
        });
        for i in self.broad.candidates(o, end) {
            let b = self.bodies[i];
            let (local, r) = geo.dynamic_spheres[i];
            if b.hidden || r == 0. {
                continue;
            }
            let p = self.level.stage.props[i].pivot;
            let center = b.transform(local, p);
            let diff = sub(center, o);
            let nearest = dot(diff, d).clamp(0., best);
            let offset = sub(diff, scale(d, nearest));
            if dot(offset, offset) > r * r + 1e-4 {
                continue;
            }
            let origin = if b.angle == 0. {
                sub(o, b.shift)
            } else {
                add(b.rotate(sub(sub(o, b.shift), p), true), p)
            };
            let dir = b.rotate(d, true);
            for &t in &geo.dynamic[i] {
                if b.inactive_root && t.go == self.level.stage.props[i].go {
                    continue;
                }

                if filter(
                    Triangle {
                        // GameObject.layer affects only that object, not the
                        // attached WeightDoor child on the passenger door.
                        layers: if b.root_layer != 0 && t.go == self.level.stage.props[i].go {
                            b.root_layer
                        } else {
                            t.layers
                        },
                        normal: b.rotate(t.normal, false),
                        ..t
                    },
                    i,
                ) {
                    if let Some(hit) = t.hit(origin, dir, best) {
                        best = hit;
                        who = Some((i, t.go))
                    }
                }
            }
        }
        who.map(|(i, go)| (best, i, go))
    }
    pub fn retarget(&mut self) {
        if !self.run.playing() || self.run.hiding.is_some() || self.run.crossing.is_some() {
            self.target = None;
            return;
        }
        self.target = self.pick(self.eye(), self.forward(), self.level.stage.player.reach);
    }
    fn pick(&self, eye: V, dir: V, reach: f32) -> Option<usize> {
        self.rack_aim(eye, dir, reach).or_else(|| {
            let (_, i, go) = self.cast(eye, dir, reach, |t, _| {
                t.layers & self.level.stage.player.pick_mask != 0
            })?;
            let p = &self.level.stage.props[i];
            // DoorRay classifies the collider's live name. A released door or
            // opened lid still occludes the ray but no longer lights the ring.
            (i != 0
                && !(p.kind == "passenger_door" && (go != p.go || self.run.opened[i])
                    || matches!(p.kind.as_str(), "glove_lid" | "microwave") && self.run.opened[i]))
                .then_some(i)
        })
    }
    fn floor(&self, at: V, step: f32, dist: f32) -> Option<f32> {
        let top = at[1] + step;
        let n = self.level.stage.player.slope_deg.to_radians().cos();
        let probe = |dx, dz| {
            self.ray(
                [at[0] + dx, top, at[2] + dz],
                [0., -1., 0.],
                step + dist,
                |t, _| t.normal[1].abs() >= n && t.layers & self.level.stage.player.body_mask != 0,
            )
            .map(|(d, _)| top - d)
        };
        let center = probe(0., 0.);
        if center.is_some() || step == 0. {
            return center;
        } // Cast under the capsule rim across sub-radius floor seams, never across a room.
        let r = self.level.stage.player.radius * 0.68;
        [(r, 0.), (-r, 0.), (0., r), (0., -r)]
            .into_iter()
            .filter_map(|(x, z)| probe(x, z))
            .max_by(f32::total_cmp)
    }
    fn clear_side(&self, p: V, delta: V) -> bool {
        self.can_stride(p, delta, |_| true)
    }
    fn can_stride(&self, p: V, delta: V, solid: impl Fn(usize) -> bool) -> bool {
        self.blocking(p, delta, solid).is_none()
    }
    fn blocking(&self, p: V, delta: V, solid: impl Fn(usize) -> bool) -> Option<usize> {
        let pl = &self.level.stage.player;
        let len = dot(delta, delta).sqrt();
        if len == 0. {
            return None;
        }
        let dir = scale(delta, 1. / len);
        let r = pl.radius;
        let h = self.body_height();
        // Cast the front of the capsule at ankle, waist and head. Offset side probes
        // keep the shoulder clear when sliding diagonally along an authored wall.
        for height in [pl.step + pl.skin + r, h * 0.5, h - r] {
            for side in [-0.73f32, 0., 0.73] {
                let o = add(p, [dir[2] * r * side, height, -dir[0] * r * side]);
                let depth = len + r * (1. - side * side).sqrt();
                if let Some((_, id)) = self.ray(o, dir, depth, |t, i| {
                    t.normal[1].abs() < pl.slope_deg.to_radians().cos()
                        && t.layers & pl.body_mask != 0
                        && solid(i)
                }) {
                    return Some(id);
                }
            }
        }
        None
    }
    pub fn step(&mut self, dt: f32, stick: [f32; 2]) {
        let dt = dt.clamp(0., 0.05);
        if !self.tick_run(dt) {
            return;
        }
        self.seconds += dt;
        self.stance_t = (self.stance_t
            + if self.crouched { dt } else { -dt } / self.level.stage.player.stance_seconds)
            .clamp(0., 1.);
        if self.traverse_tick(dt) || self.run.hiding.is_some() {
            return;
        }
        let (s, c) = self.yaw.sin_cos();
        let [x, z] = pc::strafe(
            stick[0],
            stick[1],
            pc::gait(false, self.crouched, false).0 * dt,
        );
        let delta = [c * x + s * z, 0., -s * x + c * z];
        let hit = self.blocking(self.feet, delta, |_| true);
        if let Some(i) = hit.filter(|&i| self.pushable(i)) {
            self.shove(i, delta)
        }
        if hit.is_none() {
            self.feet = add(self.feet, delta)
        } else {
            for v in [[delta[0], 0., 0.], [0., 0., delta[2]]] {
                if self.clear_side(self.feet, v) {
                    self.feet = add(self.feet, v)
                }
            }
        }
        let p = &self.level.stage.player;
        let fall = p.fall_speed * dt;
        self.feet[1] = self
            .floor(self.feet, p.step + p.skin, fall + 0.02)
            .unwrap_or(self.feet[1] - fall);
        if self.feet[1] < p.feet[1] - 130. {
            self.feet = p.feet
        }
        self.find_zone();
        self.retarget()
    }
    pub fn press(&mut self, b: Button) {
        match b {
            Button::Crouch => {
                if !self.crouched || self.can_stand_at(self.feet) {
                    self.crouched = !self.crouched
                }
            }
            Button::Secondary => self.toggle_hide(),
            Button::Info => self.info = !self.info,
            Button::Timer => self.timer = !self.timer,
            Button::Skip => self.skip_title(),
            Button::Interact | Button::Use => {
                if !pc::can_act(false, false, false, !self.run.playing()) {
                    return;
                }
                if b == Button::Use && self.held == Some(self.level.stage.cabinet.bow) {
                    self.release_dart();
                    self.retarget();
                    return;
                }
                self.retarget();
                if let Some(i) = self.target {
                    let p = &self.level.stage.props[i];
                    if p.kind == "item" || p.kind == "nailed_board" && self.run.opened[i] {
                        if b == Button::Interact {
                            self.pickup(i);
                        }
                    } else {
                        self.interact(i);
                    }
                }
            }
            Button::Drop => self.drop_held(),
            _ => {}
        }
        self.sync_colliders();
        self.retarget()
    }
    fn pickup(&mut self, i: usize) {
        if pc::pickup(true, self.level.stage.props[i].item_id.is_some()) != pc::Pickup::Equip
            || (i == self.level.stage.cabinet.driver && self.bodies[i].root_layer == 0)
        {
            return;
        }
        if self.nest_blocks(i) {
            self.warn_crow();
            return;
        }
        if self.held.is_some() {
            self.drop_held();
        }
        self.run.drawer_items[i] = None;
        self.held = Some(i);
        self.run.sound = Some(
            if self.level.stage.props[i]
                .name
                .to_lowercase()
                .contains("key")
            {
                "HouseKey"
            } else {
                "HousePickup"
            },
        );
        self.bodies[i].hidden = true;
        self.bodies[i].awake = false;
        self.bodies[i].impact_pending = false;
    }
    fn drop_held(&mut self) {
        if pc::drop_item(self.held.is_some(), true, true) != pc::DropItem::Spawn {
            return;
        }
        let Some(i) = self.held else { return };
        let eye = self.eye();
        let fwd = self.forward();
        let right = [self.yaw.cos(), 0., -self.yaw.sin()];
        let up = cross(fwd, right);
        let p = &self.level.stage.props[i];
        let [x, y, z] = p.drop_offset.unwrap_or([0., 0., 0.]);
        let offset = add(add(scale(right, x), scale(up, y)), scale(fwd, z));
        let len = dot(offset, offset).sqrt();
        let where_ = if len > 0. {
            let dir = scale(offset, 1. / len);
            let d = self
                .ray(eye, dir, len, |t, id| {
                    id != i && t.layers & self.level.stage.player.body_mask != 0
                })
                .map_or(len, |(hit, _)| (hit - 0.04).max(0.));
            add(eye, scale(dir, d))
        } else {
            eye
        };
        let body = &mut self.bodies[i];
        body.hidden = false;
        body.shift = sub(where_, p.pivot);
        if let Some([x, y, z, a]) = p.drop_turn {
            // Camera yaw, then pitch around camera right; compose with the
            // relative orientation of the original Inventory drop transform.
            let (sy, cy) = (0.5 * self.yaw).sin_cos();
            let (sp, cp) = (0.5 * self.pitch).sin_cos();
            let q = [-cy * sp, sy * cp, sy * sp];
            let w = cy * cp;
            let (s, c) = (0.5 * a).sin_cos();
            let v = scale([x, y, z], s);
            body.quaternion(
                add(add(scale(q, c), scale(v, w)), cross(q, v)),
                w * c - dot(q, v),
            );
        }
        body.velocity = scale(fwd, self.level.stage.player.drop_speed);
        body.awake = true;
        body.impact_pending = true;
        self.held = None;
    }
    pub fn focus_text(&self) -> &str {
        self.target
            .map(|i| self.level.stage.props[i].name.as_str())
            .unwrap_or("")
    }
    pub fn context_name(&self) -> &str {
        if self.run.hiding.is_some() {
            "Leave hiding place"
        } else if let Some(i) = self.run.zone {
            &self.level.stage.zones[i].name
        } else {
            ""
        }
    }
    pub fn held_name(&self) -> &str {
        self.held
            .map(|i| self.level.stage.props[i].name.as_str())
            .unwrap_or("")
    }
}

#[cfg(test)]
mod level_tests {
    use super::*;
    pub(super) fn load() -> Game {
        let root = std::path::PathBuf::from(
            std::env::var_os("PC_STAGE")
                .expect("Run tools/stage_level.py first and set PC_STAGE to its native/house dir"),
        );
        let read = |name: &str| std::fs::read(root.join(name)).unwrap();
        Game::new(
            Level::load(
                &read("level.json"),
                read("vertices.bin"),
                read("indices.bin"),
                &read("collision.bin"),
            )
            .unwrap(),
        )
    }
    fn aim(g: &mut Game, at: V) {
        let delta = sub(at, g.eye());
        let want_yaw = delta[0].atan2(delta[2]);
        let want_pitch = delta[1].atan2(delta[0].hypot(delta[2]));
        g.look([(want_yaw - g.yaw) / 2.5, (g.pitch - want_pitch) / 2.5], 1.)
    }
    fn walk_to_bedroom_vase(g: &mut Game) {
        let start = g.feet;
        for _ in 0..37 {
            g.step(1. / 60., [0., 1.])
        }
        assert!((g.feet[0] - start[0] + 3.7).abs() < 0.02);
        assert!((g.feet[1] - start[1]).abs() < 0.2);
        aim(g, [7.895, 22.73, -9.927]);
        assert_eq!(g.focus_text(), "Granny's vase");
    }
    #[test]
    #[ignore = "requires the staged original PC assets"]
    fn staged_walk_interact_drop_and_occlusion() {
        let mut g = load();
        g.begin(RunConfig {
            granny: false,
            ..Default::default()
        });
        g.press(Button::Skip);
        walk_to_bedroom_vase(&mut g);
        g.press(Button::Interact);
        let i = g.held.unwrap();
        assert_eq!(g.held_name(), "Granny's vase");
        assert!(g.bodies[i].hidden);
        g.press(Button::Drop);
        assert!(g.held.is_none() && !g.bodies[i].hidden);
        assert_ne!(g.bodies[i].shift, [0.; 3]);
        let old = g.eye();
        g.press(Button::Crouch);
        for _ in 0..16 {
            g.step(1. / 60., [0.; 2])
        }
        assert!(g.eye()[1] < old[1] - 0.5);
        assert!(g.level.stage.granny.spawns.iter().all(|&p| !g
            .level
            .stage
            .nav
            .route(p, g.feet)
            .is_empty()));
    }
    #[test]
    #[ignore = "requires the staged original PC assets"]
    fn staged_bed_hiding_by_input() {
        let mut g = load();
        g.begin(RunConfig {
            granny: false,
            ..Default::default()
        });
        g.press(Button::Skip);
        for _ in 0..42 {
            g.step(1. / 60., [0., -1.]);
            if g.shows(Button::Secondary) {
                break;
            }
        }
        assert_eq!(g.context_name(), "Hide under bed");
        g.press(Button::Secondary);
        let cam = g.eye();
        assert_eq!(g.context_name(), "Leave hiding place");
        for _ in 0..70 {
            g.step(1. / 60., [1., 1.]);
        }
        assert_eq!(g.eye(), cam);
        g.press(Button::Secondary);
        assert!(g.run.hiding.is_none());
        assert!(g.eye()[1] > cam[1] + 1.);
    }
    #[test]
    #[ignore = "requires the staged original PC assets"]
    fn staged_bed_hiding_during_grannys_investigation() {
        // Matched runs: same spawn, drop, time and player position. Only the
        // Secondary press differs. No moving the agent or forcing a chase.
        for seed in [0, 98] {
            for hide in [false, true] {
                let mut g = load();
                g.begin(RunConfig {
                    granny: true,
                    difficulty: 1,
                    seed,
                    ..Default::default()
                });
                g.press(Button::Skip);
                walk_to_bedroom_vase(&mut g);
                g.press(Button::Interact);
                assert_eq!(g.held_name(), "Granny's vase");
                let east = add(g.eye(), [10., 0., 0.]);
                aim(&mut g, east);
                for _ in 0..120 {
                    g.step(1. / 60., [0., 1.]);
                    if g.shows(Button::Secondary) {
                        break;
                    }
                }
                assert_eq!(g.context_name(), "Hide under bed");
                let into_room = add(g.eye(), [-10., 0., 0.]);
                aim(&mut g, into_room);
                g.press(Button::Drop);
                assert!(g.held.is_none());
                if hide {
                    g.press(Button::Secondary);
                }
                assert_eq!(g.run.hiding.is_some(), hide);
                let mut visited = false;
                let mut left = false;
                for _ in 0..110 * 60 {
                    g.step(1. / 60., [0.; 2]);
                    if !g.run.playing() {
                        break;
                    }
                    let d = sub(g.run.agent, g.feet);
                    let distance_sq = dot(d, d);
                    visited |= distance_sq < g.level.stage.granny.capture.powi(2);
                    left = visited && distance_sq > g.level.stage.granny.range_sq;
                    if hide && left {
                        break;
                    }
                }
                assert_eq!(g.run.day, 1);
                if hide {
                    assert!(
                        left && g.run.playing(),
                        "Granny must investigate and leave: seed {seed}"
                    );
                    assert_eq!(g.context_name(), "Leave hiding place");
                    g.press(Button::Secondary);
                    assert!(g.run.hiding.is_none() && g.run.playing());
                } else {
                    assert_eq!(
                        g.run.phase,
                        Outcome::Caught,
                        "same drop, out in the open: seed {seed}"
                    );
                }
            }
        }
    }
    #[test]
    #[ignore = "requires the staged original PC assets"]
    fn staged_patrol_capture_days_and_door_states() {
        let mut g = load();
        g.begin(RunConfig {
            granny: true,
            difficulty: 0,
            preset: 0,
            ..Default::default()
        });
        g.press(Button::Skip);
        let from = g.run.agent;
        for _ in 0..120 {
            g.step(1. / 60., [0.; 2])
        }
        assert!(dot(sub(from, g.run.agent), sub(from, g.run.agent)) > 0.2);
        let agent = g.level.stage.granny.prop;
        assert!(g
            .level
            .stage
            .batches
            .iter()
            .any(|b| b.4 == agent && b.9 == g.run.pose));
        // Isolate contact against the real scene geometry, deliberately separate
        // from the signed-device play test (which has NO state-setting API).
        for day in 1..=5 {
            let floor = g.level.stage.nav.nearest(g.feet).1;
            g.run.agent = add(floor, [0., 0., -0.9]);
            g.run.agent_yaw = 0.;
            for _ in 0..35 {
                g.step(1. / 60., [0.; 2]);
                if g.run.phase == Outcome::Caught {
                    break;
                }
            }
            assert_eq!(g.run.phase, Outcome::Caught, "capture day {day}");
            for _ in 0..100 {
                g.step(1. / 60., [0.; 2])
            }
            if day < 5 {
                assert_eq!(g.run.phase, Outcome::Dawn);
                assert_eq!(g.run.day, day + 1);
                g.press(Button::Skip)
            }
        }
        assert_eq!(g.run.phase, Outcome::GameOver);
        for (difficulty, extra) in [(0, false), (1, false), (2, false), (3, true)] {
            g.begin(RunConfig {
                granny: false,
                difficulty,
                extra_locks: extra,
                ..Default::default()
            });
            g.press(Button::Skip);
            let id = |kind: &str, bit: u32, g: &Game| {
                g.level
                    .stage
                    .props
                    .iter()
                    .position(|p| p.kind == kind && p.bit == bit)
                    .unwrap()
            };
            let hold = |num, g: &mut Game| {
                g.held = g
                    .level
                    .stage
                    .props
                    .iter()
                    .position(|p| p.item_id == Some(num))
            };
            let exit = id("exit", 0, &g);
            g.interact(exit);
            assert!(g.run.playing());
            hold(16, &mut g);
            g.interact(exit);
            assert!(g.run.playing());
            let plank = id("plank", 0, &g);
            hold(14, &mut g);
            g.interact(plank);
            g.interact(plank);
            assert!(g.bodies[plank].hidden);
            for (bit, num) in [(1, 15), (2, 2), (4, 2), (8, 11), (16, 3)] {
                if g.run.required & bit == 0 {
                    continue;
                }
                let i = id("lock", bit, &g);
                hold(16, &mut g);
                g.interact(i);
                assert_eq!(g.run.locks & bit, 0);
                hold(num, &mut g);
                g.interact(i);
                assert_eq!(g.run.locks & bit, bit)
            }
            if g.run.required & 32 != 0 {
                hold(28, &mut g);
                let screws: Vec<_> = g
                    .level
                    .stage
                    .props
                    .iter()
                    .enumerate()
                    .filter_map(|(i, p)| (p.kind == "screw").then_some(i))
                    .collect();
                for i in screws {
                    g.interact(i)
                }
                g.interact(id("panel", 32, &g));
                g.interact(id("lever", 32, &g));
            }
            hold(16, &mut g);
            g.interact(exit);
            assert_eq!(g.run.phase, Outcome::Escaped);
        }
    }
}

#[cfg(test)]
mod walkthrough;
