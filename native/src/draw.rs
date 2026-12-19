//! Backend-independent geometry. Contiguous atlas draws retain painter order.
use crate::{
    idle::Idle,
    layout::Viewport,
    paint::{Display, Quad, WHITE},
};
pub type Vertex = [f32; 8];
pub fn vertices(q: &Quad) -> [Vertex; 6] {
    let [x, y, w, h] = q.xy;
    let [u, v, r, b] = q.uv;
    let [cr, cg, cb, ca] = q.color;
    let (sn, cs) = q.angle.to_radians().sin_cos();
    [
        (0., 0., u, v),
        (1., 0., r, v),
        (0., 1., u, b),
        (0., 1., u, b),
        (1., 0., r, v),
        (1., 1., r, b),
    ]
    .map(|(i, j, s, t)| {
        let (dx, dy) = ((i - 0.5) * w, (j - 0.5) * h);
        [
            x + w * 0.5 + cs * dx - sn * dy,
            y + h * 0.5 + sn * dx + cs * dy,
            s,
            t,
            cr,
            cg,
            cb,
            ca,
        ]
    })
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Layer {
    Menu = 0,
    Meter = 1,
}
pub struct Batch<T> {
    pub page: T,
    pub start: u32,
    pub count: u32,
    bounds: [f32; 4],
}
impl<T> Batch<T> {
    pub fn intersects(&self, [x, y, w, h]: [f32; 4]) -> bool {
        let [a, b, c, d] = self.bounds;
        a < x + w && c > x && b < y + h && d > y
    }
}
pub fn pack<T>(
    d: &Display,
    mut resolve: impl FnMut(&str) -> Result<T, String>,
) -> Result<(Vec<Vertex>, Vec<Batch<T>>), String> {
    let mut verts = Vec::with_capacity(d.quads.len() * 6);
    let mut batches = Vec::new();
    let mut last = None;
    for q in &d.quads {
        if last != Some(q.page.as_str()) {
            batches.push(Batch {
                page: resolve(&q.page)?,
                start: verts.len() as u32,
                count: 0,
                bounds: [
                    f32::INFINITY,
                    f32::INFINITY,
                    f32::NEG_INFINITY,
                    f32::NEG_INFINITY,
                ],
            });
            last = Some(q.page.as_str());
        }
        let b = batches.last_mut().unwrap();
        for v in vertices(q) {
            b.bounds[0] = b.bounds[0].min(v[0]);
            b.bounds[1] = b.bounds[1].min(v[1]);
            b.bounds[2] = b.bounds[2].max(v[0]);
            b.bounds[3] = b.bounds[3].max(v[1]);
            verts.push(v)
        }
        b.count += 6;
    }
    Ok((verts, batches))
}
/// At most four moving quads per frame; UI and FPS have their own persistent meshes.
pub struct SceneDraw<'a> {
    pub view: Viewport,
    pub camera: &'static str,
    pub idle: &'a Idle,
    pub seconds: f64,
    pub capsule: Option<Quad>,
    pub contrast: f32,
    pub blur: bool,
}
impl SceneDraw<'_> {
    pub fn plate(&self) -> &'static str {
        match self.camera {
            "hall" => "cam-hall",
            "achievements" => "cam-achievements",
            "capsule" => "cam-capsule",
            "shop" => "cam-shop",
            "tips" => "cam-tips",
            _ => "cam-options",
        }
    }
    pub fn background(&self, w: u32, h: u32) -> Quad {
        Quad::new(
            self.plate(),
            self.view.cover(w as f32, h as f32),
            [0., 0., 1., 1.],
            WHITE,
            0.,
        )
    }
    pub fn poses(&self) -> [Option<Quad>; 2] {
        if self.camera != "hall" || self.blur {
            return [None, None];
        }
        let f = self.idle.phase(self.seconds);
        let n = f as usize;
        let a = f.fract();
        [
            Some(self.idle.sample(self.view, n, 1.)),
            (a > 0.005).then(|| {
                self.idle
                    .sample(self.view, (n + 1).min(self.idle.frames - 1), a)
            }),
        ]
    }
}
