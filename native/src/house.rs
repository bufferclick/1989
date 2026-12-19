//! First playable systems reconstructed from the PC release. Native Windows code
//! is never loaded. Level measurements, pivots, colliders and starting values are
//! compiled by tools/stage_level.py from serialized level1, not a hand-made map.
use crate::controls::Button;
use serde::Deserialize;
use std::collections::HashMap;
use std::time::Instant;

pub const MAX_PROPS: usize = 32;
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
);
#[derive(Deserialize)]
pub struct Prop {
    pub name: String,
    pub kind: String,
    pub pivot: V,
    pub item_id: Option<i32>,
}
#[derive(Deserialize)]
pub struct Player {
    pub feet: V,
    pub yaw: f32,
    pub eye: f32,
    pub height: f32,
    pub radius: f32,
    pub step: f32,
    pub slope_deg: f32,
    pub speed: f32,
    pub fall_speed: f32,
    pub pitch_limits: [f32; 2],
    pub reach: f32,
}
#[derive(Deserialize)]
pub struct Stage {
    pub format: u32,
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
}
impl Triangle {
    fn new(v: [V; 3]) -> Option<Self> {
        let n = cross(sub(v[1], v[0]), sub(v[2], v[0]));
        let len = dot(n, n).sqrt();
        (len > 1e-6).then(|| Self {
            v,
            normal: scale(n, 1. / len),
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
struct Physics {
    tri: Vec<Triangle>,
    cells: HashMap<(i32, i32), Vec<usize>>,
    large: Vec<usize>,
    dynamic: Vec<Vec<Triangle>>,
}
const CELL: f32 = 5.;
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
            cells: Default::default(),
            large: vec![],
            dynamic: vec![vec![]; owners],
        };
        for row in bytes.chunks_exact(40) {
            let val = |i: usize| row[i * 4..i * 4 + 4].try_into().unwrap();
            let v: [V; 3] = std::array::from_fn(|i| {
                std::array::from_fn(|j| f32::from_le_bytes(val(3 * i + j)))
            });
            let id = u32::from_le_bytes(val(9)) as usize;
            if id >= owners || !v.iter().flatten().all(|f| f.is_finite() && f.abs() < 1e5) {
                return Err("Invalid PC collider".into());
            }
            let Some(t) = Triangle::new(v) else { continue };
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
            if (x1 - x0 + 1) as i64 * (z1 - z0 + 1) as i64 > 256 {
                geo.large.push(i)
            } else {
                for x in x0..=x1 {
                    for z in z0..=z1 {
                        geo.cells.entry((x, z)).or_default().push(i)
                    }
                }
            }
        }
        Ok(geo)
    }
    // Queries touch only cells intersecting the short swept path. Duplicate face visits
    // at cell boundaries are harmless (boolean/nearest-hit queries only).
    fn near(&self, p: V, q: V, r: f32, mut f: impl FnMut(Triangle)) {
        for x in cell(p[0].min(q[0]) - r)..=cell(p[0].max(q[0]) + r) {
            for z in cell(p[2].min(q[2]) - r)..=cell(p[2].max(q[2]) + r) {
                if let Some(ids) = self.cells.get(&(x, z)) {
                    for &i in ids {
                        f(self.tri[i])
                    }
                }
            }
        }
        for &i in &self.large {
            f(self.tri[i])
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
        let s: Stage = serde_json::from_slice(header).map_err(|e| e.to_string())?;
        if s.format != 1
            || s.props.is_empty()
            || s.props.len() > MAX_PROPS
            || s.page_count == 0
            || s.page_count > 32
            || !verts.len().is_multiple_of(28)
            || !indices.len().is_multiple_of(2)
        {
            return Err("Invalid PC level header".into());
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
    angle: f32,
    shift: V,
    hidden: bool,
}
impl Body {
    fn transform(self, v: V, p: V) -> V {
        let (s, c) = self.angle.sin_cos();
        let [x, y, z] = sub(v, p);
        add(add([c * x + s * z, y, -s * x + c * z], p), self.shift)
    }
}
pub struct Game {
    pub level: Level,
    pub feet: V,
    pub yaw: f32,
    pub pitch: f32,
    pub crouched: bool,
    pub seconds: f32,
    pub timer: bool,
    pub info: bool,
    pub target: Option<usize>,
    pub held: Option<usize>,
    pub last: Option<Instant>,
    bodies: Vec<Body>,
}
impl Game {
    pub fn new(level: Level) -> Self {
        let p = &level.stage.player;
        let feet = p.feet;
        let yaw = p.yaw;
        let count = level.stage.props.len();
        Self {
            level,
            feet,
            yaw,
            pitch: 0.,
            crouched: false,
            seconds: 0.,
            timer: false,
            info: false,
            target: None,
            held: None,
            last: None,
            bodies: vec![Body::default(); count],
        }
    }
    pub fn restart(&mut self) {
        let p = &self.level.stage.player;
        self.feet = p.feet;
        self.yaw = p.yaw;
        self.pitch = 0.;
        self.crouched = false;
        self.seconds = 0.;
        self.timer = false;
        self.info = false;
        self.last = None;
        self.target = None;
        self.held = None;
        self.bodies.fill(Body::default())
    }
    pub fn eye(&self) -> V {
        add(
            self.feet,
            [0., self.level.stage.player.eye * self.stance(), 0.],
        )
    }
    fn stance(&self) -> f32 {
        if self.crouched {
            0.55
        } else {
            1.
        }
    }
    pub fn forward(&self) -> V {
        let (s, c) = self.yaw.sin_cos();
        let (up, flat) = self.pitch.sin_cos();
        [s * flat, up, c * flat]
    }
    pub fn look(&mut self, delta: [f32; 2], sensitivity: f32) {
        self.yaw = (self.yaw + delta[0] * 2.5 * sensitivity) % std::f32::consts::TAU;
        let [lo, hi] = self.level.stage.player.pitch_limits;
        self.pitch =
            (self.pitch - delta[1] * 2.5 * sensitivity).clamp(lo.to_radians(), hi.to_radians());
        self.retarget();
    }
    fn nearby(&self, p: V, q: V, r: f32, mut f: impl FnMut(Triangle, usize)) {
        let geo = &self.level.physics;
        geo.near(p, q, r, |t| f(t, 0));
        for (i, body) in self.bodies.iter().enumerate().skip(1) {
            if body.hidden {
                continue;
            }
            let pivot = self.level.stage.props[i].pivot;
            let center = add(pivot, body.shift);
            if (center[0] - p[0]).abs() > (q[0] - p[0]).abs() + 12. + r
                || (center[2] - p[2]).abs() > (q[2] - p[2]).abs() + 12. + r
            {
                continue;
            }
            for src in &geo.dynamic[i] {
                let t = if body.angle == 0. && body.shift == [0.; 3] {
                    *src
                } else {
                    let (s, c) = body.angle.sin_cos();
                    let [x, y, z] = src.normal;
                    Triangle {
                        v: src.v.map(|v| body.transform(v, pivot)),
                        normal: [c * x + s * z, y, -s * x + c * z],
                    }
                };
                f(t, i)
            }
        }
    }
    fn ray(
        &self,
        o: V,
        d: V,
        dist: f32,
        filter: impl Fn(Triangle, usize) -> bool,
    ) -> Option<(f32, usize)> {
        let mut best = dist;
        let mut who = None;
        self.nearby(o, add(o, scale(d, dist)), 0., |t, i| {
            if filter(t, i) {
                if let Some(hit) = t.hit(o, d, best) {
                    best = hit;
                    who = Some(i)
                }
            }
        });
        who.map(|i| (best, i))
    }
    pub fn retarget(&mut self) {
        self.target = self
            .ray(
                self.eye(),
                self.forward(),
                self.level.stage.player.reach,
                |_, _| true,
            )
            .and_then(|(_, i)| (i != 0).then_some(i))
    }
    fn floor(&self, at: V, step: f32, dist: f32) -> Option<f32> {
        let top = at[1] + step;
        let n = self.level.stage.player.slope_deg.to_radians().cos();
        self.ray([at[0], top, at[2]], [0., -1., 0.], step + dist, |t, _| {
            t.normal[1].abs() >= n
        })
        .map(|(d, _)| top - d)
    }
    fn clear_side(&self, p: V, delta: V) -> bool {
        let pl = &self.level.stage.player;
        let len = dot(delta, delta).sqrt();
        if len == 0. {
            return true;
        }
        let dir = scale(delta, 1. / len);
        let r = pl.radius;
        let h = pl.height * self.stance();
        // Cast the front of the capsule at ankle, waist and head. Offset side probes
        // keep the shoulder clear when sliding diagonally along an authored wall.
        for height in [(pl.step + 0.06).max(r), h * 0.5, h - r] {
            for side in [-0.73f32, 0., 0.73] {
                let o = add(p, [dir[2] * r * side, height, -dir[0] * r * side]);
                let depth = len + r * (1. - side * side).sqrt();
                if self
                    .ray(o, dir, depth, |t, _| {
                        t.normal[1].abs() < pl.slope_deg.to_radians().cos()
                    })
                    .is_some()
                {
                    return false;
                }
            }
        }
        true
    }
    pub fn step(&mut self, dt: f32, stick: [f32; 2]) {
        let dt = dt.clamp(0., 0.05);
        self.seconds += dt;
        let (s, c) = self.yaw.sin_cos();
        let len = stick[0].hypot(stick[1]).max(1.);
        let speed =
            self.level.stage.player.speed * dt / len * if self.crouched { 0.55 } else { 1. };
        let delta = [
            (c * stick[0] + s * stick[1]) * speed,
            0.,
            (-s * stick[0] + c * stick[1]) * speed,
        ];
        if self.clear_side(self.feet, delta) {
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
            .floor(self.feet, p.step + 0.015, fall + 0.02)
            .unwrap_or(self.feet[1] - fall);
        if self.feet[1] < p.feet[1] - 130. {
            self.feet = p.feet
        }
        self.retarget()
    }
    pub fn press(&mut self, b: Button) {
        match b {
            Button::Crouch => {
                let p = &self.level.stage.player;
                if !self.crouched
                    || self
                        .ray(
                            self.eye(),
                            [0., 1., 0.],
                            p.height * (1. - self.stance()) + p.radius,
                            |_, _| true,
                        )
                        .is_none()
                {
                    self.crouched = !self.crouched
                }
            }
            Button::Info => self.info = !self.info,
            Button::Timer => self.timer = !self.timer,
            Button::Interact => {
                self.retarget();
                if let Some(i) = self.target {
                    match self.level.stage.props[i].kind.as_str() {
                        "door" => {
                            self.bodies[i].angle = if self.bodies[i].angle == 0. {
                                std::f32::consts::FRAC_PI_2
                            } else {
                                0.
                            }
                        }
                        "item" => {
                            if self.held.is_some() {
                                self.drop_held()
                            }
                            self.held = Some(i);
                            self.bodies[i].hidden = true;
                        }
                        _ => {}
                    }
                }
            }
            Button::Drop => self.drop_held(),
            _ => {}
        }
        self.retarget()
    }
    fn drop_held(&mut self) {
        let Some(i) = self.held else { return };
        let eye = self.eye();
        let fwd = [self.yaw.sin(), 0., self.yaw.cos()];
        let dist = self
            .ray(eye, fwd, 1.8, |_, _| true)
            .map(|(d, _)| (d - 0.35).max(0.))
            .unwrap_or(1.8);
        let mut where_ = add(eye, scale(fwd, dist));
        where_[1] = self.floor(where_, 0., 20.).unwrap_or(self.feet[1]) + 0.025;
        self.bodies[i].shift = sub(where_, self.level.stage.props[i].pivot);
        self.bodies[i].hidden = false;
        self.held = None;
    }
    pub fn focus_text(&self) -> &str {
        self.target
            .map(|i| self.level.stage.props[i].name.as_str())
            .unwrap_or("")
    }
    pub fn held_name(&self) -> &str {
        self.held
            .map(|i| self.level.stage.props[i].name.as_str())
            .unwrap_or("")
    }
    pub fn uniforms(&self, aspect: f32, fov: f32) -> Vec<f32> {
        let f = self.forward();
        let right = [self.yaw.cos(), 0., -self.yaw.sin()];
        let up = cross(f, right);
        let eye = self.eye();
        let cot = 1. / (0.5 * fov.clamp(40., 110.).to_radians()).tan();
        let (zn, zf) = (0.065, 280.);
        let z = zf / (zf - zn);
        let row = |v: V, k: f32, b: f32| [v[0] * k, v[1] * k, v[2] * k, b - k * dot(eye, v)];
        let rows = [
            row(right, cot / aspect, 0.),
            row(up, cot, 0.),
            row(f, z, -zn * z),
            row(f, 1., 0.),
        ];
        let mut out = vec![0.; 16 + 8 * MAX_PROPS];
        for j in 0..4 {
            for i in 0..4 {
                out[j * 4 + i] = rows[i][j]
            }
        }
        for (i, b) in self.bodies.iter().enumerate() {
            let p = self.level.stage.props[i].pivot;
            let (s, c) = b.angle.sin_cos();
            out[16 + 4 * i..20 + 4 * i].copy_from_slice(&[p[0], p[2], c, s]);
            let off = 16 + 4 * MAX_PROPS + 4 * i;
            out[off..off + 4].copy_from_slice(&[
                b.shift[0],
                b.shift[1],
                b.shift[2],
                if b.hidden { 0. } else { 1. },
            ]);
        }
        out
    }
    pub fn visible(&self, b: &Draw) -> bool {
        if b.4 > 0 {
            return !self.bodies[b.4].hidden;
        }
        let v = sub([b.5, b.6, b.7], self.eye());
        dot(v, self.forward()) + b.8 > 0. && dot(v, v) < (280. + b.8).powi(2)
    }
}
